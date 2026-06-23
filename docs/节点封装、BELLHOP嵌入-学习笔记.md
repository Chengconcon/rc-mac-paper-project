### 一、节点复用功能

#### 1. NS3节点模型：

NS-3 中，**节点（Node）** 是一个“空容器”，本身不具备任何网络功能，通过向节点**聚合（Aggregate）** 或**安装（Install）** 组件对象。

`Node` 是 ns3::Node 类的实例，其职责包括：

* 管理一组 **NetDevice** 对象（网络设备，如网卡）
* 管理一组 **Application** 对象（运行在节点上的应用）
* 管理协议栈（如 TCP/IP 栈）的引用（通过聚合方式）
* 提供唯一的节点 ID 和系统 ID（用于分布式仿真）

**Node 本身不包含任何协议栈或应用逻辑** 。它只是这些对象的容器，并提供访问接口。

#### 2. 节点功能扩展机

##### 2.1 聚合（Aggregation）机制

NS-3 使用 **聚合** 来将各种功能对象附加到节点上。例如，TCP/IP 协议栈是通过 `InternetStackHelper` 的 `Install` 方法，将 `Ipv4L3Protocol`、`TcpL4Protocol` 等对象聚合到 Node 上的：

```
// 典型用法：安装 TCP/IP 协议栈
InternetStackHelper stack;
stack.Install (nodes);
```

##### 2.2 Node类显式扩展口列表

Node类内部维护了三个核心列表，框架层面的扩展口：

| 内置列表                   | 存储对象类型                | 说明                                                                                                                                            |
| -------------------------- | --------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| **Applications**     | `Application` 对象        | 所有应用层程序都挂在这里                                                                                                                        |
| **NetDevices**       | `NetDevice` 对象          | 所有网络设备（网卡、水声Modem）都挂在这里                                                                                                       |
| **ProtocolHandlers** | 回调函数（ProtocolHandler） | 用于协议解复用，按协议号（如EtherType）注册上层协议接收函数[](https://www.nsnam.org/docs/release/3.7/manual/manual_60.html#Node-and-NetDevices) |

这三个列表是Node基类直接维护的，属于框架级的扩展口。

#### 3. Application 类与应用挂接机制

##### 3.1  `Application` 是 ns3::Application 的派生类，定义了应用的通用生命周期：

* `StartApplication()`：仿真开始时执行（由 Simulator 调用）
* `StopApplication()`：仿真停止时执行
* `SetStartTime()` / `SetStopTime()`：指定应用起止时间

所有用户定义的应用都必须继承 `Application` 并重写上述方法。NS-3 内置了多个具体应用，如 `UdpEchoClient`、`PacketSink`、`OnOffApplication` 等。

##### **3.2 挂接应用**本质上是创建一个 Application 对象，并将其添加到 Node 的 Application 列表中。

通常通过 `ApplicationHelper` 完成：

```
// 示例：创建 UDP 回显服务器应用
UdpEchoServerHelper echoServer (9);
ApplicationContainer serverApps = echoServer.Install (nodes.Get (0));
serverApps.Start (Seconds (1.0));
serverApps.Stop (Seconds (10.0));
```

`Install()` 方法内部会：

1. 调用 `CreateObject<ApplicationType>()` 创建应用对象。
2. 调用 `node->AddApplication(app)` 将应用添加到节点。
3. 返回 `ApplicationContainer` 供后续控制。

#### 4. 节点的二次封装与三次实例化

##### 4.1 二次封装：定义“汇聚节点”和“普通节点”

由于节点本身是组合式的，通常不封装 `Node`，而是通过 **创建函数或工厂类** 来封装特定节点类型所需的组件组合。

例如，你可以创建一个 `NodeFactory` 类：

```
class NodeFactory {
public:
    static Ptr<Node> CreateSinkNode() {
        Ptr<Node> node = CreateObject<Node>();
        // 1. 安装 TCP/IP 协议栈（如果需要）
        InternetStackHelper().Install(node);
        // 2. 创建 NetDevice（如点对点或水声设备）
        //    ... 根据拓扑后续处理
        // 3. 创建并添加应用
        Ptr<SinkApplication> sinkApp = CreateObject<SinkApplication>();
        node->AddApplication(sinkApp);
        sinkApp->SetStartTime(Seconds(0.0));
        sinkApp->SetStopTime(Seconds(1000.0));
        return node;
    }

    static Ptr<Node> CreateSensorNode(Time period) {
        Ptr<Node> node = CreateObject<Node>();
        InternetStackHelper().Install(node);
        // 添加传感器应用
        Ptr<SensorApplication> sensorApp = CreateObject<SensorApplication>();
        sensorApp->SetPeriod(period);
        node->AddApplication(sensorApp);
        return node;
    }
};
```

这样，就通过预制常用的工厂类 `NodeFactory`，完成了 **二次封装** ：将特定组合（协议栈 + 应用 + 可能有的设备）封装成函数。

##### 4.2 三次调用：实例化与参数配置

###### 4.2.1 在仿真脚本中，只需调用工厂函数即可创建所需节点：

```
// 创建汇聚节点 1、2
Ptr<Node> sink1 = NodeFactory::CreateSinkNode();
Ptr<Node> sink2 = NodeFactory::CreateSinkNode();

// 创建普通节点 1、2
Ptr<Node> sensor1 = NodeFactory::CreateSensorNode(Seconds(5));
Ptr<Node> sensor2 = NodeFactory::CreateSensorNode(Seconds(10));
```

###### 4.2.2 更复杂的配置（如位置、移动模型），可以在创建后继续设置：

```
MobilityHelper mobility;
mobility.SetPositionAllocator("ns3::GridPositionAllocator", ...);
mobility.Install(sink1);
mobility.Install(sensor1);
```

**三次实例化** ：调用封装好的工厂方法，生成实际仿真中使用的节点对象。

#### 5. NS-3 预留的功能扩展接口

如2.2所述，Node 内部维护了三个核心列表（Applications、NetDevices、ProtocolHandlers），它们构成了直接扩展点。而其他功能（如移动模型、能量模型）则通过聚合机制挂接，不在列表层面直接体现。下表将七类典型扩展点与 Node 核心列表的关联进行了融合，并补充了挂接方式说明。

| 挂接位置 / 方式                      | 扩展点             | 实现方式                                      | 用途                             | 支持功能（示例类）                                                                                     |
| ------------------------------------ | ------------------ | --------------------------------------------- | -------------------------------- | ------------------------------------------------------------------------------------------------------ |
| **Applications 列表**          | 自定义 Application | 继承 `Application`                          | 实现新应用层协议或节点行为       | `SensorApplication`（周期发送）`SinkApplication`（接收融合）`HilBridgeApplication`（半实物桥接） |
| **NetDevices 列表**            | 自定义 NetDevice   | 继承 `NetDevice`                            | 模拟新型网络设备（如水声 Modem） | `AcousticNetDevice`：水声物理层收发，集成 Bellhop 传输模型                                           |
| **NetDevices ↔ Channel 关联** | 自定义 Channel     | 继承 `Channel`                              | 模拟新型物理介质（如水声信道）   | `AcousticChannel`：管理节点间水声传播环境，提供时延与路径损耗                                        |
| **ProtocolHandlers 列表**      | 自定义协议栈       | 实现 `Ipv4L3Protocol` 等接口                | 替代或扩展 TCP/IP 协议栈         | `UwProtocolStack`：水声专用协议（如延迟容忍网络）                                                    |
| **ProtocolHandlers 列表**      | 自定义路由协议     | 实现 `Ipv4RoutingProtocol`                  | 增加新的路由算法                 | `UwFloodingRouting`（水声泛洪）`UwDepthBasedRouting`（深度路由）                                   |
| **聚合机制（Object 聚合）**    | 自定义移动模型     | 继承 `MobilityModel`                        | 实现新的节点运动方式             | `UnderwaterMobilityModel`：模拟洋流、浮标漂移等                                                      |
| **聚合机制（Object 聚合）**    | 自定义能量模型     | 继承 `EnergySource` / `DeviceEnergyModel` | 实现新电源或能耗行为             | `BatteryEnergySource`（水下电池）`AcousticEnergyModel`（水声通信能耗）                             |

* **Applications 列表** ：Node 通过 `AddApplication()` 将 Application 对象加入该列表，仿真器自动调用其 Start/Stop 方法。

* **NetDevices 列表** ：Node 通过 `AddNetDevice()` 加入 NetDevice 对象。NetDevice 通常关联一个 Channel，信道不属于 Node 但由 NetDevice 引用。
* **ProtocolHandlers 列表** ：通过 `Node::RegisterProtocolHandler()` 注册回调函数，用于按协议号（如 EtherType）分发接收到的数据包。
* **聚合机制** ：任何继承自 `Object` 的类都可以通过 `AggregateObject()` 挂接到 Node，然后通过 `GetObject<T>()` 访问。移动模型、能量模型等都是通过这种方式附加，而不在 Node 的显式列表中。

#### 6. 典型二、三次封装设计

**二次封装** 的本质就是为常用的节点类型（汇聚节点、普通节点、半实物节点）预先定义好  **功能组合模板** ，并通过 **可配置参数接口** 将模板中的可变部分暴露出来，供三次实例化时按需调整。

##### 6.1. 先明确节点的“功能/属性边界”

以 **普通传感器节点** 为例，其功能边界可以归纳为：

| 功能模块   | 可变参数                                     | 缺省值（表示禁用/休眠）      |
| ---------- | -------------------------------------------- | ---------------------------- |
| 应用层     | 发送周期、数据包大小、目的地址、端口         | 不安装应用（节点不上发数据） |
| 网络层     | 是否安装 TCP/IP 栈                           | 安装（默认启用）             |
| 物理层设备 | 设备类型（点对点/水声）、发射功率、频率      | 安装默认水声设备             |
| 移动模型   | 移动类型（静态/随机游走/航路点）、速度、边界 | 不安装移动模型（节点固定）   |
| 能量模型   | 初始能量、能耗参数                           | 不安装能量模型（无限能量）   |
| 追踪/日志  | 是否开启 pcap 或 ascii 追踪                  | 不开启                       |

汇聚节点类似，但应用层是接收行为（可配置接收端口、是否融合等）。半实物节点还需配置桥接参数（UDP 端口、远端地址等）。这些“功能/属性边界”就是二次封装时需要暴露的  **配置接口** 。


##### 6.2. 设计“预制挂接口”——方法工厂与参数类

###### 6.2.1 定义一个参数配置类（用于传递所有可调参数）

```
class SensorNodeConfig {
public:
    // 应用层参数
    Time sendPeriod = Seconds(10);      // 发送周期，默认 10 秒
    uint32_t packetSize = 512;          // 数据包大小
    Ipv4Address dstAddr = "10.0.0.1";   // 目的地址
    uint16_t dstPort = 9;               // 目的端口

    // 物理层参数（可扩展）
    double txPower = 170;               // 发射功率（dB re uPa）
    double freq = 12000;                // 频率（Hz）

    // 移动模型参数
    std::string mobilityType = "static"; // "static", "randomWalk", "waypoint"
    std::string mobilityBounds = "0|1000|0|1000|-100|-20";
    double speed = 1.0;

    // 能量模型参数（缺省表示禁用）
    double initialEnergy = 0.0;          // <=0 表示不安装能量模型
    // ... 其他能耗参数

    // 追踪参数
    bool enablePcap = false;
    std::string pcapFilePrefix = "sensor";
};
```

###### 6.2.2 创建节点工厂方法（一次封装，嵌入功能边界 + 暴露参数接口）

```
class NodeFactory {
public:
    static Ptr<Node> CreateSensorNode(const SensorNodeConfig& cfg) {
        Ptr<Node> node = CreateObject<Node>();

        // 1. 安装网络协议栈（默认启用）
        InternetStackHelper stack;
        stack.Install(node);

        // 2. 安装物理设备（这里使用水声设备，参数从 cfg 读取）
        Ptr<AcousticNetDevice> device = CreateObject<AcousticNetDevice>();
        device->SetTxPower(cfg.txPower);
        device->SetFrequency(cfg.freq);
        // 设备需要关联到信道，由拓扑层后续处理，此处只创建设备并挂接
        node->AddDevice(device);

        // 3. 安装应用（根据配置决定是否创建）
        if (cfg.sendPeriod > Seconds(0)) {
            Ptr<SensorApplication> app = CreateObject<SensorApplication>();
            app->SetPeriod(cfg.sendPeriod);
            app->SetPacketSize(cfg.packetSize);
            app->SetDestination(cfg.dstAddr, cfg.dstPort);
            node->AddApplication(app);
            app->SetStartTime(Seconds(0.0));
            app->SetStopTime(Seconds(Simulator::Now().GetSeconds() + 3600)); // 运行1小时
        }

        // 4. 安装移动模型
        if (cfg.mobilityType == "static") {
            // 不安装移动模型，节点位置固定（位置由外部设置）
        } else if (cfg.mobilityType == "randomWalk") {
            MobilityHelper mobility;
            mobility.SetPositionAllocator("ns3::RandomBoxPositionAllocator", ...);
            mobility.SetMobilityModel("ns3::RandomWalk2dMobilityModel",
                                      "Bounds", RectangleValue(ParseBounds(cfg.mobilityBounds)),
                                      "Speed", DoubleValue(cfg.speed));
            mobility.Install(node);
        } // 可扩展其他模型

        // 5. 安装能量模型（若 initialEnergy > 0）
        if (cfg.initialEnergy > 0) {
            Ptr<BasicEnergySource> source = CreateObject<BasicEnergySource>();
            source->SetInitialEnergy(cfg.initialEnergy);
            source->Install(node);
            // 关联设备能耗模型（如 AcousticEnergyModel）
            Ptr<AcousticEnergyModel> energyModel = CreateObject<AcousticEnergyModel>();
            energyModel->SetEnergySource(source);
            device->SetEnergyModel(energyModel);
        }

        // 6. 追踪配置
        if (cfg.enablePcap) {
            PcapHelper pcap;
            // 为设备启用 pcap
            pcap.EnablePcap(cfg.pcapFilePrefix, device);
        }

        return node;
    }
};
```

这样，**二次封装** 就完成了：`CreateSensorNode` 预置了所有标准功能，并通过 `SensorNodeConfig` 暴露了所有可调节的接口。

---

##### 6.3. 三次实例化：调用工厂 + 参数化

在仿真脚本中，只需为每个节点创建独立的配置对象（可以共享默认值，也可以覆盖特定字段）：

```
// 默认配置
SensorNodeConfig defaultConfig;

// 实例化普通节点 1：使用默认配置
Ptr<Node> sensor1 = NodeFactory::CreateSensorNode(defaultConfig);

// 实例化普通节点 2：覆盖发送周期和目的地址
SensorNodeConfig config2;
config2.sendPeriod = Seconds(5);
config2.dstAddr = Ipv4Address("10.0.0.2");
Ptr<Node> sensor2 = NodeFactory::CreateSensorNode(config2);

// 实例化普通节点 3：禁用应用层（不上报数据），仅用作移动中继
SensorNodeConfig config3;
config3.sendPeriod = Seconds(0);   // 缺省即禁用
Ptr<Node> sensor3 = NodeFactory::CreateSensorNode(config3);
```

对于汇聚节点，可以设计类似的 `SinkNodeConfig` 和 `CreateSinkNode` 工厂，暴露接收端口、数据融合策略等参数。半实物节点则增加桥接配置。

---

##### 6.4. 关于“缺省即代表该功能休眠/禁用”

在工厂方法内部，通过判断参数值来决定是否创建相关组件：

* **应用层** ：`if (cfg.sendPeriod > Seconds(0))` → 安装应用，否则不安装（休眠）。
* **移动模型** ：`if (cfg.mobilityType == "static")` → 不安装移动模型（节点位置固定），其他类型才安装。
* **能量模型** ：`if (cfg.initialEnergy > 0)` → 安装能量源和能耗模型，否则节点无限能量。

这种设计使得三次实例化时，只需传递必要的非缺省参数，未指定的参数自动采用默认值，且 `0` 或空字符串等特定值可以显式禁用某项功能。

#### 总结：二次封装与三次实例化的关系

| 步骤                               | 工作内容                                                | 产出                                        |
| ---------------------------------- | ------------------------------------------------------- | ------------------------------------------- |
| **功能/属性边界分析**        | 确定节点包含哪些可选功能模块及可变参数                  | 节点功能清单                                |
| **二次封装（预制挂接口）**   | 设计参数类 + 工厂方法，将功能组合固化为模板，参数可配置 | `SensorNodeConfig` + `CreateSensorNode` |
| **三次实例化（参数化调用）** | 在仿真脚本中创建配置对象，调用工厂生成具体节点          | 多个节点实例，每个实例可独立调整参数        |

后续开发时只需编写不同的配置文件或初始化代码，即可快速组装出所需场景，无需重复编写节点创建逻辑。


## 汇聚节点与普通节点各层可选内容一览

汇聚节点：

| 层次                     | 可选类型 / 模型     | 说明 / 关键参数                                                       |
| ------------------------ | ------------------- | --------------------------------------------------------------------- |
| **应用层**         | `SinkApplication` | 仅接收数据；可配置监听端口、数据融合策略（直接转发/聚合）、统计输出。 |
|                          | `NullApplication` | 不运行任何应用，节点仅用于路由或中继。                                |
| **网络层（路由）** | `StaticRouting`   | 静态路由，需配置路由表条目，适用于星型拓扑（汇聚节点作为中心）。      |
|                          | `GlobalRouting`   | ns-3 全局路由，自动计算最短路径，适合静态拓扑。                       |
|                          | `OlsrRouting`     | 优化链路状态路由，适用于半静态网络。                                  |
|                          | `Flooding`        | 泛洪路由（需自定义实现），简单但开销大。                              |
|                          | `AODV`            | 按需距离矢量路由，适合移动场景（汇聚节点也可作为普通节点参与路由）。  |
| **链路层（MAC）**  | `Csma`            | 载波侦听多路访问，需配置退避窗口、重试次数。                          |
|                          | `Aloha`           | 纯 ALOHA，配置重传策略。                                              |
|                          | `TDMA`            | 时分多址，需时隙分配表（汇聚节点常作为同步源）。                      |
|                          | `RtsCts`          | 基于 RTS/CTS 握手，减少数据冲突，配置 RTS 阈值等。                    |
|                          | `Dacap`           | 水下自适应竞争访问协议，适合水声网络。                                |
|                          | `NoMac`           | 无 MAC 层竞争（点对点直连时使用）。                                   |

普通节点：


| 层次                     | 可选类型 / 模型       | 说明 / 关键参数                                           |
| ------------------------ | --------------------- | --------------------------------------------------------- |
| **应用层**         | `SensorApplication` | 周期性发送数据，配置发送周期、数据包大小、目的地址/端口。 |
|                          | `BurstApplication`  | 突发流量，配置突发开始/持续时间、发送间隔。               |
|                          | `CbrApplication`    | 恒定比特率，配置速率、数据包大小。                        |
|                          | `NullApplication`   | 不产生数据，仅作为中继。                                  |
| **网络层（路由）** | `StaticRouting`     | 静态路由，常用于汇聚节点直达。                            |
|                          | `Flooding`          | 泛洪，用于多跳自组网，配置 TTL。                          |
|                          | `AODV`              | 按需路由，适合移动场景。                                  |
|                          | `DSR`               | 动态源路由。                                              |
|                          | `OLSR`              | 优化链路状态路由。                                        |
|                          | `GlobalRouting`     | 全局路由（静态拓扑）。                                    |
| **链路层（MAC）**  | `Csma`              | 载波侦听，配置退避窗口、重试。                            |
|                          | `Aloha`             | 纯 ALOHA，配置重传策略。                                  |
|                          | `TDMA`              | 时分多址，需全网时隙同步（可由汇聚节点调度）。            |
|                          | `RtsCts`            | RTS/CTS 握手，减少数据冲突。                              |
|                          | `Dacap`             | 水下自适应竞争访问协议。                                  |
|                          | `T-Lohi`            | 基于循环侦听的 MAC，适合稀疏水声网络。                    |
|                          | `NoMac`             | 无竞争（仅用于点对点链路）。                              |



### 二、BELLHOP嵌入NS-3

理想需求架构：

```
用户输入：温盐深剖面、海底地形、收发位置（可能是时变的）
    ↓
系统自动调用 Bellhop 引擎计算声线
    ↓
返回多径时延、幅度、传播损耗
    ↓
ns-3 物理层据此模拟信号传播
```

#### 1. 现有研究实际形态

根据 ns-3 官方文档和近期学术研究，目前 Bellhop 与 ns-3 的集成方式都是  **离线预处理 + 在线查表** ：

| 方案来源                       | 工作方式                                                                         | 特点                                   |
| ------------------------------ | -------------------------------------------------------------------------------- | -------------------------------------- |
| ns-3 UAN 官方框架              | 通过 `create-dat` 工具预先运行 Bellhop，生成 `.dat` 数据库文件，仿真时读取  | 环境固定，无法时变                     |
| 2024年《水下无人系统学报》论文 | 在 NS-3 上构建 Bellhop 信道模型，但仍是基于预先生成的声线文件                    | 已验证可行性，但环境参数静态           |
| Aqua-Sim-NG 模块               | 支持 Bellhop 简化的声学信道模型，通过查表方式获取多径                            | 高保真，但仍需预处理                   |
| WOSS + Bellhop                 | 世界海洋仿真系统与 Bellhop 结合，可自动获取环境数据，但仍需预计算                | 环境数据来源自动化，但声场计算仍是离线 |

 **关键发现** ：ns-3 官方在 UAN 框架的文档中明确说明，详细的海洋声学模型因运行时开销太大，不适合网络级仿真，因此其设计就是离线预处理方案。

#### 2. 计算性能问题

Bellhop 是 Fortran 编写的射线追踪程序，单次运行（一个收发位置对）通常需要：

* 中等复杂度环境：0.1-1 秒
* 复杂环境（多海底反射、深水）：数秒到数十秒

如果温盐深剖面是时变的，那意味着：

* 每个时刻的环境都不同
* 预计算网格可能无限大
* 实时调用 Bellhop 的频率会更高

网络仿真中，每发送一个数据包都需要获取信道响应。如果有 100 个节点，每秒发送 10 个包，那就是  **1000 次/秒 的 Bellhop 调用** ，完全不可行。

#### 3. 推荐的实现架构：分层封装 + 渐进增强

##### 3.1 核心原则

* **计算与仿真分离** ：将 Bellhop 声线追踪计算全部移至仿真前的离线阶段，运行时仅做查表与插值。
* **空间网格化** ：将仿真海域离散为三维网格，预先计算任意两个网格点间的信道冲激响应（CIR），运行时根据节点实际位置在网格间插值。
* **增量更新** ：节点位置变化时，信道响应通过插值动态更新，无需重复调用 Bellhop。

##### 3.2 总体框架图

```
┌─────────────────────────────────────────────────────────────────┐
│                    用户配置层（JSON）                            │
│  温盐深剖面、海底地形、三维空间范围、网格分辨率、通信载频            │
└─────────────────────────────┬───────────────────────────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│              环境参数解析与预处理模块（Python）                   │
│  - 解析温盐深数据 → 生成 Bellhop 环境文件 (.env)                 │
│  - 根据利用信道互易性，只需计算一半声线数据                        │
│  - 生成网格化数据库 (.dat / .bin)                                │
└─────────────────────────────┬───────────────────────────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│              Bellhop 数据管理模块（C++ / ns-3）                   │
│  - 加载预计算数据库                                              │
│  - 运行时空间插值（三线性插值）                                  │
│  - 返回多径 PDP（Power Delay Profile）                          │
└─────────────────────────────┬───────────────────────────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│              UAN 物理层（扩展 ns-3 UanPhyGen）                    │
│  - 调用 Bellhop 模块获取信道响应                                 │
│  - 多径调度（为每个路径独立调度接收事件）                        │
│  - SINR/PER 计算                                                 │
└─────────────────────────────────────────────────────────────────┘
```

通过 **离线预计算网格数据库 + 运行时插值** ，在保证水声物理精度的前提下，使 ns-3 能够高效支持节点移动场景。与实时调用 Bellhop 相比，运行时性能提升 3-5 个数量级，完全满足网络级仿真需求。后续可根据项目需要，扩展为支持环境参数时变（多时间片数据库）或更高效的插值算法。
