![VCX Smart WC](docs/images/banner.png)

# VCX 智能马桶 Home Assistant 集成

通过蓝牙在 Home Assistant 中控制 VCX-Knob 智能马桶。无需云端、账号或互联网连接。

[English](README.md)（以英文版为准）

> [!WARNING]
> 本集成仅在模拟马桶上测试过，尚未在真实设备上测试。首次使用清洗功能或调节温度时，请确保无人就座。

## 要求

- Home Assistant 2026.2.3 或更高版本
- 马桶附近有蓝牙适配器，或支持主动连接的 ESPHome 蓝牙代理
- 马桶的蓝牙名称以 `VCX-Knob` 开头

## 安装

1. 在 HACS 右上角菜单中选择**自定义存储库**。
2. 添加 `https://github.com/RandomJury/HA-VCX-SmartWC`，类型选择**集成**，然后下载 **VCX Smart WC**。
3. 重启 Home Assistant。
4. 关闭马桶的手机应用，因为马桶可能一次只接受一个连接。
5. 打开**设置 > 设备与服务**，马桶应显示为已发现。如果没有，请选择**添加集成**并搜索 **VCX Smart WC**。

如果之前使用过 `ha-vcx-knob`，请先将其删除。实体名称已更改，自动化需要相应更新。

## 语言

将 Home Assistant 的语言设为简体中文后，所有名称会自动显示为中文。

## 说明

- 无需配对。手机应用也不进行配对。
- 命令与 **DM Toilet Control** 应用一致。小冲水、夜灯和润壁不在该应用中，默认禁用。
- 大多数马桶只接收命令，不上报状态。此时 Home Assistant 显示最后一次发送的值。
- 如果同时使用手机应用，请在选项中关闭**保持连接**。

## 隐私

本集成不含任何网络代码，也不安装额外的软件包，仅通过 Home Assistant 自带的蓝牙功能与马桶通信。

## 致谢

基于以下 MIT 许可证项目：[NNNNzs/ha-vcx-knob](https://github.com/NNNNzs/ha-vcx-knob)、[rafal83/ha-smart-toilet-ble](https://github.com/rafal83/ha-smart-toilet-ble)、[AidenShaw2020/ha-vcx-knob-mod](https://github.com/AidenShaw2020/ha-vcx-knob-mod)。本项目与 VCX 没有关联。
