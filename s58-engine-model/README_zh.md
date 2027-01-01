# BMW S58 · G82 M4 Competition RWD · 1:4 展示模型
这是一套参考公开照片及 BMW 技术培训资料重新设计的比例模型，**不是 BMW 原厂 CAD 或扫描模型**。方向：X 为发动机纵轴（负 X 为前端皮带轮），+Y 为进气侧，-Y 为排气侧，Z 向上。所有 STL 使用毫米，并保留共同的装配坐标（因此单独导入时位置可能不是床面中心）。

## 版本

- **V0.1 / Long block**：01—07，缸体、缸垫、缸盖、RWD 油底壳、后正时盖、气门室盖、机油盖。这一版用于检查结构比例和拆件方式。
- **V0.2 / 外围附件**：01—31，增加六支进气歧管、水冷中冷器、节气门、两组三合一排气歧管、双涡轮增压器、两块隔热罩、前附件支架、发电机、空调压缩机、皮带轮、增压管路、进气管路、机油滤清器与冷却模块、双高压油泵、冷却管线、G8x 风格声学装饰盖、装饰盖文字及三色标志。
- V0.3（不在本次交付范围）：设计真实的插接、定位销、装配间隙、打印方向、支撑、分色并做切片/实体试装。当前 3MF 为装配展示文件，不是可直接开始打印的已切片项目。

## 使用方法

1. 在 Bambu Studio / 其他 3MF 查看器打开版本对应的 Assembly.3mf，可检查总成模型。标准 3MF 对各零件使用基础颜色属性；不同软件的颜色呈现、部件组织方式可能不同。
2. ZIP 里的 parts/ 按编号提供独立 STL。需要切片单件时，拖入所需 STL，放在打印板上重新调整方向、自动排列并添加支撑。当前模型还没有安排打印盘。
3. S58_Editable_Source.blend 包含按命名集合划分的可编辑原始几何（非合并 STL）；用 Blender 4.3 或兼容版本打开，在 Outliner 中按集合编辑。隐藏 08—31 集合即可看 V0.1。
4. build_s58.py 是生成模型的参数化 Blender Python 脚本。调用方式示例：`blender -b -t 6 --python build_s58.py -- ./export` 生成可编辑源场景。随后以 `blender -b ./export/S58_Editable_Source.blend -t 6 --python resume_s58.py -- ./export export` 导出 STL，或将最后一个参数改为 render 渲染预览。package_s58.py 根据网格报告、STL 生成 3MF，需要 Python + NumPy。
5. mesh_report.json 记录每个导出零件的边界、三角面数量、拓扑边检查和连通岛数量。某些部件由独立字母、螺钉或管线组成，拥有多个连通岛，需要在 V0.3 决定是否合并、单独印制或重新设计。

## 尺寸与数据来源

- 原厂缸径 84 mm；本模型名义缸孔直径 21 mm（1:4）。
- 缸心距 22.75 mm 为建模假设（实际 91 mm 未在本次资料中独立核实），其他未取得实测的铸件尺寸、曲面、筋、螺孔、涡轮和管线位置均按参考图估算。
- 本模型仅为外部结构/装配展示，不包含真实曲轴、活塞、机械正时传动、完整内部油水道或能运转的机械结构。缸孔、部分气口与油底壳内部作展示性简化。
- 未进行真机扫描、尺寸公差验证或碰撞/实体装配验证。缸体内部位置、附件接口、涡轮几何和管线走向不应用于制造真实车辆部件。
- 原 S54 3MF 仅用于缩放、拆件和细节粒度参考；未复制其网格。

参考资料（公开）：
- BMW Group University Technical Training, ST1926 S58 Engine: https://bmwtechinfo.bmwgroup.com/tech_training_manual/ST1926%20S58%20Engine.pdf （2019 技术手册，早期 F97/F98 版本，外围件以 G8x 参考校正）
- RealOEM G82 M4 Competition: https://www.realoem.com/bmw/enUS/showparts?diagId=11_8755&id=33AZ-USA---G82-BMW-M4+Competition
- G82/G80 S58 RWD dismantled assembly: https://mperformance.parts/products/bmw-m2-m3-m4-g80-g81-g82-g83-g87-competition-s58b30-rwd-complete-engine-only-7000kms-on-it
- G80/G82 OEM intake review: https://www.mishimoto.eu/engineering/2021/05/bmw-g80-m3-g82-m4-intake-kit-stock-review-2021
- S58 intake manifold / intercooler reference: https://titanmotorsports.com/products/used-intake-manifold-intercooler-for-2021-bmw-s58-g80-g82-g81-g87-m2-m3-m4

## 本次导出检查
| 版本 | 命名组件数 | 三角面数 | 总成边界尺寸（mm） | 非流形边数 |
|---|---:|---:|---|---:|
| V0.1 | 7 | 527,910 | 171.2 × 71.7 × 140.75 | 0 |
| V0.2 | 31 | 1,079,578 | 191.35 × 143.92 × 155.03 | 0 |

V0.1 的 7 个零件均为单一连通实体。V0.2 有 5 个多连通岛的命名零件：皮带与皮带轮（2）、后涡轮进气管（2）、油泵与油轨（2）、冷却管线（3）、装饰盖文字（9）。这些是 V0.3 需要拆分或重新连接的内容，并非已验证的打印装配件。网格已做体素融合及自适应简化，仍未验证跨部件穿插、打印支撑或装配间隙。3MF 颜色仅用于显示，不含 AMS 配置及切片参数。
