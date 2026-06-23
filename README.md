<<<<<<< HEAD
# NS3 Factory

NS3 Factory 是一个面向多项目复用的水下通信定位一体化数字孪生平台。当前版本已经完成从场景配置、环境构建、实验模板、运行监视到结果归档的工程闭环，可用于通信评估、定位量测建模、真实海洋环境导入、半实物桥接与实验资产沉淀。

## 1. 当前版本能力摘要

- 统一场景模型：节点、链路、拓扑、协议、桥接、运行参数均以场景 JSON 为主数据源。
- 模型编排工作台：前端支持场景配置、运行监视和结果分析视图切换。
- 环境库主链：支持 SSP、bathymetry、Bellhop 环境库构建，并接入 WOA23 / GEBCO2020 真实数据导入。
- 量测主链：已具备默认量测引擎与自适应测距量测引擎。
- 试验编排：实验模板支持保存、应用到当前场景和派生新试验场景。
- 资产沉淀：支持 history、experiment archive 与多归档报告生成。
- 半实物链路：HIL 已支持 container / UDP / Serial 三类 transport。

## 2. 系统架构图

```mermaid
flowchart LR
    A[前端控制台\n总览 / 模型编排 / 环境库 / 实验模板 / 试验资产 / 系统设置]
    B[Python 后端\nFastAPI + API + 资源治理]
    C[标准化资产层\nscenarios / env_databases / woss_sources / templates / archives]
    D[C++ 仿真核心\nns3_factory_demo.exe]
    E[外部环境工具\nBellhop 兼容 exe / WOA23 / GEBCO2020]

    A --> B
    B --> C
    B --> D
    B --> E
    D --> B
```

更详细的图示、对象模型和功能流程见 [docs/系统架构总览.md](docs/%E7%B3%BB%E7%BB%9F%E6%9E%B6%E6%9E%84%E6%80%BB%E8%A7%88.md)。

## 3. 文档导航

建议按以下顺序阅读：

1. [docs/系统架构总览.md](docs/%E7%B3%BB%E7%BB%9F%E6%9E%B6%E6%9E%84%E6%80%BB%E8%A7%88.md)：系统分层、对象模型和主流程图。
2. [开发文档.md](%E5%BC%80%E5%8F%91%E6%96%87%E6%A1%A3.md)：工程主线、架构约束、实现状态和维护原则。
3. [需求文档.md](%E9%9C%80%E6%B1%82%E6%96%87%E6%A1%A3.md)：功能目标、业务边界与正式需求说明。
4. [docs/界面信息架构方案.md](docs/%E7%95%8C%E9%9D%A2%E4%BF%A1%E6%81%AF%E6%9E%B6%E6%9E%84%E6%96%B9%E6%A1%88.md)：当前前端导航、页面职责与跨页流程。
5. [docs/环境部署指南.md](docs/%E7%8E%AF%E5%A2%83%E9%83%A8%E7%BD%B2%E6%8C%87%E5%8D%97.md)：构建、启动、验证与排障。
6. [docs/开发学习记录.md](docs/%E5%BC%80%E5%8F%91%E5%AD%A6%E4%B9%A0%E8%AE%B0%E5%BD%95.md)：阶段演进、交接说明和当前工作重点。
7. [docs/文档导航与维护规范.md](docs/%E6%96%87%E6%A1%A3%E5%AF%BC%E8%88%AA%E4%B8%8E%E7%BB%B4%E6%8A%A4%E8%A7%84%E8%8C%83.md)：文档分层与更新规则。

## 4. 关键对象关系

```mermaid
flowchart TD
    A[环境资产\nWOSS source / profile / cache / env database]
    B[场景\n节点 / 链路 / 拓扑 / 协议]
    C[实验模板\n环境库选择 / 量测引擎 / 运行参数]
    D[运行结果\nmetrics / events / rays]
    E[试验归档与报告]

    A --> B
    B --> C
    C --> D
    D --> E
```

## 5. 最小启动方式

最省事的启动方式是直接运行根目录下的 `start.bat`。它会自动启动后端、等待健康检查并拉起前端页面。

说明：首次运行时后端冷启动可能需要 10 到 20 秒。如果前端先显示初始化失败页面，保持后端窗口开启，稍后点击“重试连接”即可。

## 6. 单独构建 C++ 可执行文件

当前推荐使用 Visual Studio 2022 生成器，这也是本仓库已经在本机验证通过的默认路径：

```powershell
$cmake = 'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe'
& $cmake -S . -B build-vs -G "Visual Studio 17 2022" -A x64
& $cmake --build build-vs --config Release
```

运行默认 Demo：

```powershell
.\build-vs\bin\Release\ns3_factory_demo.exe
```

若明确使用单配置生成器（如 Ninja），可改走 `build/` 路径：

```powershell
cmake -S . -B build -G Ninja
cmake --build build
.\build\bin\ns3_factory_demo.exe
```

## 7. 目录索引

```text
.
|-- backend/                FastAPI 后端与资源编排
|-- docs/                   架构、界面、部署、学习记录与维护规范
|-- frontend/               React + TypeScript 前端控制台
|-- include/ns3_factory/    C++ 抽象接口与核心头文件
|-- scenarios/              标准化场景与回归场景
|-- schemas/                JSON Schema 与配置约束
|-- src/                    C++ 运行时实现
|-- data/                   环境库、WOSS、模板等持久化资产
|-- 开发文档.md             工程主线、架构约束和实现状态
`-- 需求文档.md             功能边界与正式需求说明
```
=======

