"""《晴空农场物语》(PocketHarvest / 大空ヘクタール農園) 本地版原型。

纯 Python 3.10 标准库实现，完全离线、可存档、数值确定（注入 random.Random(seed)）。
模块划分对应原版核心系统：

- models      核心数据结构（FarmState 等）与错误类型
- config      全局常量与 data/*.json 数据加载
- crops       作物种植 / 生长 / 收获 / 品种改良
- animals     动物养殖 / 名産品产出
- facilities  观光设施 / 游客吸引
- economy     金钱记账 / 农场形象 / 出荷依頼（订单）
- day         Farm 主控类与 advance_day() 天数推进循环
- save        JSON 本地存档（saves/，带版本号与原子写）
"""

__version__ = "0.1.0"