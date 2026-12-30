# AviationE6BKit

零依赖 Python 航空 E6B 计算工具：把经典 E6B 飞行计算尺（风三角、高度、真空速、燃油、单位换算）做成可脚本调用的函数库与命令行工具。

> ⚠️ **仅供学习，非飞行依据。** 本工具未经适航认证，计算含近似（如气压高度 1000 ft/inHg、密度高度 120 ft/°C）。实际飞行请以官方资料、航行通告与飞机手册为准。

[English](README.en.md) · [繁體中文](README.zh-TW.md)

## 功能

- **风三角**：由真航线、真空速、风向风速求风修正角、应飞航向与地速；也可由航向反算航迹与漂移角
- **跑道风分量**：顶风/顺风与侧风分量（正侧风 = 风从右侧来）
- **高度**：气压高度（inHg 与 hPa/QNH 两种输入）、ISA 标准温度、密度高度
- **真空速估算**：由校准空速与空气密度比估算 TAS，另有「每 1000 ft 加 2%」经验法与马赫数
- **时间/燃油/航程**：航行时间、距离、地速互算；含储备的燃油需求、续航时间、航程、燃油消耗率
- **下降与转弯**：下降顶点距离、标准转弯率所需坡度
- **单位换算**：kt/mph/kmh/m·s⁻¹、nm/km/mi/m、ft/m/in、gal/L、lb/kg、inHg/hPa、°C/°F
- **CLI**：`wind`、`track`、`crosswind`、`density`、`tas`、`fuel`、`convert` 子命令

约定：方向为度（0–360，自北顺时针），速度为节（kt），距离为海里（nm），高度为英尺（ft）；风向为风**来向**（与 METAR 一致）。

## 安装

零依赖，只需 Python 3.8+。克隆后直接使用，或把 `aviation_e6b_kit.py` 拷进你的项目：

```bash
git clone <repo-url>
cd aviatione6bkit
python3 -m aviation_e6b_kit --help
```

## 用法

作为库导入：

```python
import aviation_e6b_kit as e6b

result = e6b.wind_correction(course_deg=90, tas_kt=100,
                             wind_dir_deg=360, wind_speed_kt=20)
print(result["heading_deg"])        # 78.46...
print(result["ground_speed_kt"])    # 97.98...
```

命令行：

```bash
python3 -m aviation_e6b_kit wind --course 90 --tas 100 --wind-dir 360 --wind-speed 20
python3 -m aviation_e6b_kit density --elevation 5000 --altimeter 29.92 --oat 30
python3 -m aviation_e6b_kit fuel --distance 240 --ground-speed 120 --burn 10
python3 -m aviation_e6b_kit convert 100 kt kmh
```

## 示例

航线 090°、真空速 100 kt、北风 20 kt（风从 360° 来，把飞机往南推，应向北修正）：

```
$ python3 -m aviation_e6b_kit wind --course 90 --tas 100 --wind-dir 360 --wind-speed 20
heading_deg=78.5
wind_correction_angle_deg=-11.5
ground_speed_kt=98.0
```

机场标高 5000 ft、高度表拨正 29.92 inHg、外界温度 30 °C 的密度高度：

```
$ python3 -m aviation_e6b_kit density --elevation 5000 --oat 30
pressure_altitude_ft=5000
isa_temperature_c=5.1
density_altitude_ft=7988
```

240 nm 航程、地速 120 kt、油耗 10 gal/h、储备 0.75 h：

```
$ python3 -m aviation_e6b_kit fuel --distance 240 --ground-speed 120 --burn 10
time_enroute=2:00
fuel_required=27.5
```

## API

| 函数 | 说明 |
|---|---|
| `normalize_heading(deg)` | 方向归一化到 [0, 360) |
| `wind_correction(course, tas, wind_dir, wind_speed)` | 风修正角、航向、地速（dict） |
| `heading_to_track(heading, tas, wind_dir, wind_speed)` | 航迹、地速、漂移角（dict） |
| `wind_components(runway, wind_dir, wind_speed)` | 顶风/侧风分量（dict） |
| `pressure_altitude(elev_ft, inhg)` / `pressure_altitude_hpa(elev_ft, qnh)` | 气压高度 |
| `isa_temperature_c(pa_ft)` | ISA 标准温度 |
| `density_altitude(pa_ft, oat_c)` | 密度高度 |
| `density_ratio(pa_ft, oat_c)` | 空气密度比 σ |
| `true_airspeed(cas_kt, pa_ft, oat_c)` | 真空速估算 |
| `tas_rule_of_thumb(cas_kt, alt_ft)` | 经验法真空速 |
| `mach_number(tas_kt, oat_c)` | 马赫数 |
| `time_enroute_hours(nm, kt)` / `distance_nm(kt, h)` / `ground_speed_kt(nm, h)` | 时间/距离/地速 |
| `fuel_required(h, burn, reserve_h=0)` | 含储备燃油需求 |
| `fuel_burn_rate(fuel, h)` | 平均油耗率 |
| `endurance_hours(fuel, burn, reserve_h=0)` | 扣除储备后可用续航 |
| `range_nm(kt, fuel, burn, reserve_h=0)` | 航程 |
| `format_duration(h)` | 小时格式化为 `H:MM` |
| `top_of_descent_distance_nm(ft, fpm, kt)` | 下降顶点距离 |
| `standard_rate_bank_angle(tas_kt, rate=3)` | 标准转弯率坡度 |
| `convert(value, from_unit, to_unit)` | 单位换算 |
| `main(argv=None)` | CLI 入口，返回退出码 |

输入非法（负速度、侧风大于真空速无法保持航线、燃油不足覆盖储备、单位类别不符等）时抛出 `ValueError`；CLI 捕获后打印 `error: ...` 并以退出码 2 结束。

## 测试

```bash
python3 -m unittest -v
```

共 50 个 unittest 用例，覆盖风三角正反算与往返一致性、跑道风分量、气压/密度高度、真空速、燃油与航程、单位换算及 CLI 输出与错误码。

## 许可证

MIT，见 [LICENSE](LICENSE)。
