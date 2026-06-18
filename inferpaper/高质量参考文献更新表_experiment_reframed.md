# 高质量参考文献更新表 experiment_reframed

## 一、总体结果

本轮主文 References 从 [1]-[33] 补齐到 [36]。前 33 条保持当前主稿的 scheduled MAC、UUV communication、residual / localization / synchronization 文献链条；新增 [34]-[36] 只用于 WOA-driven replay 的数据源与 SSP 构造依据。

## 二、新增 WOA References

| 编号 | 文献定位 | 新状态 | 使用位置 |
|---:|---|---|---|
| [34] | NOAA/NCEI World Ocean Atlas 2023 product page | 新增 | Section VI-A WOA replay workflow |
| [35] | WOA23 Temperature, Volume 1, NOAA Atlas NESDIS 89 | 新增 | Section VI-A WOA temperature field / SSP construction |
| [36] | WOA23 Salinity, Volume 2, NOAA Atlas NESDIS 90 | 新增 | Section VI-A WOA salinity field / SSP construction |

新增引用写入主文如下：

- [34] NOAA National Centers for Environmental Information, "World Ocean Atlas 2023," 2024. [Online]. Available: https://www.ncei.noaa.gov/products/world-ocean-atlas. Accessed: Jun. 17, 2026.
- [35] A. V. Mishonov et al., *World Ocean Atlas 2023, Volume 1: Temperature*. NOAA Atlas NESDIS 89, 2024, doi: 10.25921/54bh-1613.
- [36] T. P. Boyer et al., *World Ocean Atlas 2023, Volume 2: Salinity*. NOAA Atlas NESDIS 90, 2024, doi: 10.25921/z356-n111.

## 三、未新增的文献

本轮未新增 Argo、SUNSET、Aqua-Sim、Aqua-Psim、real-sea MAC comparison，也未新增未核验 DOI。AB-MAC、AS-MAC 和 NSPP-MAC 继续作为参数、结构和不确定性建模锚点，不在当前 validation 中写成直接 protocol-level baseline。

## 四、正文闭合性

新稿 Section VI-A 中 WOA temperature and salinity fields 相关句子引用 [34]-[36]，References 尾部同步补齐 [34]-[36]，避免正文 WOA 引用悬空。
