# 知识图谱视图（自动生成）

> 生成日期：2026-12-27 · 共 44 个节点 / 72 条边

```mermaid
flowchart LR
  n0(["通识与跨学科"])
  n1[["自然科学"]]
  n2[["历史与文明"]]
  n3[["心理、认知与哲学"]]
  n4[["经济、组织与社会"]]
  n5[["艺术、设计与美学"]]
  n6[["工程、数学与系统"]]
  n7(["AI 应用与前端技术"])
  n8[["LLM 基础与能力边界"]]
  n9[["Agent 与工具调用"]]
  n10[["评估、安全与成本"]]
  n11[["前端架构与工程化"]]
  n12[["交互与 Web 3D"]]
  n13[["交付、协作与运维"]]
  n14(["医疗信息化与医院客户运营"])
  n15[["医疗政策与支付"]]
  n16[["医院信息系统与数据"]]
  n17[["患者关系与企微私域"]]
  n18[["专科业务与临床协作"]]
  n19[["医疗质量与患者安全"]]
  n20[["合规、数据安全与伦理"]]
  n21["默会知识<br/>L0/1"]
  n22["医生采纳与最小可用场景<br/>L0/3"]
  n23["患者运营价值度量<br/>L2/3"]
  n24["触达边界与医患信任<br/>L1/3"]
  n25["患者旅程与复诊时点<br/>L0/2"]
  n26["慢病与术后随访闭环<br/>L0/2"]
  n27["服务对象是家长（儿童患者场景）<br/>L0/2"]
  n28["企业微信客户联系能力边界<br/>L0/2"]
  n29["好友与患者主索引关联<br/>L0/2"]
  n30["患者分层与标签 / 分群<br/>L0/2"]
  n31["私域到院转化漏斗<br/>L0/2"]
  n32["医生时间成本与激励<br/>L0/2"]
  n33["医生个人 IP 与医院资产归属<br/>L0/2"]
  n34["线上复诊与首诊边界<br/>L0/2"]
  n35["有效好友怎么定义？有没有比好友数更能说明价值的指标？"]
  n36["分层到底要不要做、怎么做？标签能否直接拿来当分层？"]
  n37["姆潘巴效应<br/>L0/1"]
  n38["操作性定义<br/>L0/1"]
  n39["归因证据等级与运营效率指数的系数怎么标定？"]
  n40["色彩恒常性 / 光照先验<br/>L0/1"]
  n41["同一件事、两种解释：终点一致、线路不同<br/>L0/1"]
  n42["设计不完备、隐含契约与 bug 转正<br/>L0/1"]
  n43["罗马混凝土的自愈合 / 热拌<br/>L0/1"]
  n0 --> n1
  n0 --> n2
  n0 --> n3
  n0 --> n4
  n0 --> n5
  n0 --> n6
  n7 --> n8
  n7 --> n9
  n7 --> n10
  n7 --> n11
  n7 --> n12
  n7 --> n13
  n14 --> n15
  n14 --> n16
  n14 --> n17
  n14 --> n18
  n14 --> n19
  n14 --> n20
  n3 --> n21
  n21 -.->|related| n18
  n21 -.->|related| n10
  n1 --> n37
  n37 -.->|related| n3
  n3 --> n38
  n37 -.->|related| n38
  n38 -.->|related| n17
  n17 --> n22
  n17 --> n23
  n17 --> n24
  n17 --> n25
  n17 --> n26
  n17 --> n27
  n17 --> n28
  n17 --> n29
  n17 --> n30
  n17 --> n31
  n17 --> n32
  n17 --> n33
  n17 --> n34
  n25 -->|prerequisite| n22
  n28 -->|prerequisite| n22
  n32 -->|causes| n22
  n25 -->|prerequisite| n26
  n25 -->|prerequisite| n27
  n27 -->|prerequisite| n30
  n23 -.->|related| n31
  n31 -.->|related| n25
  n30 -.->|related| n31
  n24 -.->|related| n20
  n24 -.->|related| n34
  n29 -.->|related| n16
  n29 -.->|related| n24
  n33 -.->|related| n22
  n33 -.->|related| n23
  n22 -->|contrasts| n30
  n32 -.->|related| n18
  n34 -.->|related| n15
  n17 --> n35
  n17 --> n36
  n35 -.->|related| n23
  n36 -.->|related| n30
  n39 -.->|related| n23
  n3 --> n40
  n40 -.->|related| n5
  n3 --> n41
  n41 -.->|related| n40
  n6 --> n42
  n42 -.->|related| n11
  n42 -.->|related| n30
  n1 --> n43
  n43 -.->|related| n2
  n42 -->|analogy| n43
  classDef core fill:#fee2e2,stroke:#dc2626
  class n22,n23,n24 core
  classDef support fill:#fef3c7,stroke:#d97706
  class n25,n26,n27,n28,n29,n30,n31,n32,n33,n34 support
  classDef periphery fill:#e0f2fe,stroke:#0284c7
  class n21,n37,n38,n40,n41,n42,n43 periphery
  classDef inbox fill:#f3e8ff,stroke:#7c3aed,stroke-dasharray:4 3
  class n35,n36,n39 inbox
```
