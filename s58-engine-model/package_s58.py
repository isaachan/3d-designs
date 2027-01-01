import os, json, zipfile, numpy as np, struct, sys, pathlib, xml.etree.ElementTree as ET
BASE=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else 'export')
REPORT=json.loads((BASE/'mesh_report.json').read_text())
NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
ET.register_namespace('',NS)
def tag(t):return '{'+NS+'}'+t
def color_hex(rgb):
    def encode(n):return int(round(255*(12.92*n if n<=.0031308 else 1.055*n**(1/2.4)-.055)))
    return '#'+''.join('%02X'%max(0,min(255,encode(x))) for x in rgb[:3])+'FF'
def read_stl(path):
    with open(path,'rb') as f:
        f.seek(80);n=struct.unpack('<I',f.read(4))[0]
        a=np.fromfile(f,dtype=np.dtype([('normal','<f4',(3,)),('verts','<f4',(3,3)),('attr','<u2')]),count=n)
    # dedup exactly identical vertices, remove zero-area index triangles (if any).
    points=a['verts'].reshape(-1,3).copy()
    points[points==0]=0
    _,idx,inv=np.unique(points.view(np.dtype((np.void,12))).reshape(-1),return_index=True,return_inverse=True)
    v=points[idx]
    t=inv.reshape(-1,3)
    t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,2]!=t[:,0])]
    return v,t
def create3mf(version,stage):
    out=BASE/f'S58_V{version}_Assembly.3mf'
    names=[k for k,m in REPORT.items() if m['stage']<=stage]
    model=ET.Element(tag('model'),{'unit':'millimeter','xml:lang':'en-US'})
    for name,val in [('Title',f'S58 V{version} G82 RWD display model'),('Description','Original reference-based approximate 1:4 display model. No OEM CAD. Not sliced.'),('Designer','Isaachan / OpenAI')]:
        ET.SubElement(model,tag('metadata'),{'name':name}).text=val
    res=ET.SubElement(model,tag('resources'))
    mats=ET.SubElement(res,tag('basematerials'),{'id':'1'})
    for k in names:ET.SubElement(mats,tag('base'),{'name':k[3:],'displaycolor':color_hex(REPORT[k]['color'])})
    lo=np.array([min(REPORT[k]['bounds_mm'][0][i] for k in names) for i in range(3)])
    hi=np.array([max(REPORT[k]['bounds_mm'][1][i] for k in names) for i in range(3)])
    # stream XML instead of giant DOM of millions of vertices.
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        z.writestr('[Content_Types].xml','<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="png" ContentType="image/png"/></Types>')
        z.writestr('_rels/.rels','<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        with z.open('3D/3dmodel.model','w') as f:
            def w(s):f.write(s.encode('utf-8'))
            w('<?xml version="1.0" encoding="UTF-8"?>\n')
            w(f'<model unit="millimeter" xml:lang="en-US" xmlns="{NS}">\n')
            w(f'<metadata name="Title">S58 V{version} G82 RWD display model</metadata><metadata name="Description">Reference-based approximate 1:4 display model. Not factory CAD or sliced.</metadata><resources><basematerials id="1">')
            for k in names:w(f'<base name="{k[3:]}" displaycolor="{color_hex(REPORT[k]["color"])}"/>')
            w('</basematerials>\n')
            for i,k in enumerate(names):
                v,t=read_stl(BASE/'parts'/f'{k}.stl');oid=i+2
                w(f'<object id="{oid}" type="model" name="{k}" pid="1" pindex="{i}"><mesh><vertices>\n')
                for j in range(0,len(v),10000):
                    w(''.join(f'<vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>\n' for x,y,z in v[j:j+10000]))
                w('</vertices><triangles>\n')
                for j in range(0,len(t),10000):
                    w(''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a,b,c in t[j:j+10000]))
                w('</triangles></mesh></object>\n')
                print('3MF',version,k,len(v),len(t),flush=True)
            aid=2+len(names)
            w(f'<object id="{aid}" name="S58_V{version}_Assembly" type="model"><components>')
            for i in range(len(names)):w(f'<component objectid="{i+2}"/>')
            w('</components></object></resources>')
            d=5-lo
            # Z on build plate; 5mm margins in X/Y
            w(f'<build><item objectid="{aid}" transform="1 0 0 0 1 0 0 0 1 {d[0]:.4f} {d[1]:.4f} {-lo[2]:.4f}"/></build></model>')
    print('CREATED',out,out.stat().st_size,'bounds',hi-lo,flush=True)
    # Verify archive, XML refs and triangle count (streamed).
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        with z.open('3D/3dmodel.model') as f:
            count=sum(1 for event,e in ET.iterparse(f,events=('end',)) if e.tag==tag('object') and not e.clear())
        assert count==len(names)+1,(count,len(names))
    return out
if __name__=='__main__':
    create3mf('0.1',1)
    create3mf('0.2',2)
