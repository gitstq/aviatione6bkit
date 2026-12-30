# AviationE6BKit

零依賴 Python 航空 E6B 計算工具：把經典 E6B 飛行計算尺（風三角、高度、真空速、燃油、單位換算）做成可由腳本呼叫的函式庫與命令列工具。

> ⚠️ **僅供學習，非飛行依據。** 本工具未經適航認證，計算含近似（如氣壓高度 1000 ft/inHg、密度高度 120 ft/°C）。實際飛行請以官方資料、航行通告與飛機手冊為準。

[简体中文](README.md) · [English](README.en.md)

## 功能

- **風三角**：由真航線、真空速、風向風速求風修正角、應飛航向與地速；也可由航向反算航跡與漂移角
- **跑道風分量**：頂風/順風與側風分量（正側風 = 風從右側來）
- **高度**：氣壓高度（inHg 與 hPa/QNH 兩種輸入）、ISA 標準溫度、密度高度
- **真空速估算**：由校準空速與空氣密度比估算 TAS，另有「每 1000 ft 加 2%」經驗法與馬赫數
- **時間/燃油/航程**：航行時間、距離、地速互算；含儲備的燃油需求、續航時間、航程、燃油消耗率
- **下降與轉彎**：下降頂點距離、標準轉彎率所需坡度
- **單位換算**：kt/mph/kmh/m·s⁻¹、nm/km/mi/m、ft/m/in、gal/L、lb/kg、inHg/hPa、°C/°F
- **CLI**：`wind`、`track`、`crosswind`、`density`、`tas`、`fuel`、`convert` 子命令

約定：方向為度（0–360，自北順時針），速度為節（kt），距離為海里（nm），高度為英尺（ft）；風向為風**來向**（與 METAR 一致）。

## 安裝

零依賴，只需 Python 3.8+。複製後直接使用，或把 `aviation_e6b_kit.py` 拷進你的專案：

```bash
git clone <repo-url>
cd aviatione6bkit
python3 -m aviation_e6b_kit --help
```

## 用法

作為函式庫匯入：

```python
import aviation_e6b_kit as e6b

result = e6b.wind_correction(course_deg=90, tas_kt=100,
                             wind_dir_deg=360, wind_speed_kt=20)
print(result["heading_deg"])        # 78.46...
print(result["ground_speed_kt"])    # 97.98...
```

命令列：

```bash
python3 -m aviation_e6b_kit wind --course 90 --tas 100 --wind-dir 360 --wind-speed 20
python3 -m aviation_e6b_kit density --elevation 5000 --altimeter 29.92 --oat 30
python3 -m aviation_e6b_kit fuel --distance 240 --ground-speed 120 --burn 10
python3 -m aviation_e6b_kit convert 100 kt kmh
```

## 範例

航線 090°、真空速 100 kt、北風 20 kt（風從 360° 來，把飛機往南推，應向北修正）：

```
$ python3 -m aviation_e6b_kit wind --course 90 --tas 100 --wind-dir 360 --wind-speed 20
heading_deg=78.5
wind_correction_angle_deg=-11.5
ground_speed_kt=98.0
```

機場標高 5000 ft、高度表撥正 29.92 inHg、外界溫度 30 °C 的密度高度：

```
$ python3 -m aviation_e6b_kit density --elevation 5000 --oat 30
pressure_altitude_ft=5000
isa_temperature_c=5.1
density_altitude_ft=7988
```

240 nm 航程、地速 120 kt、油耗 10 gal/h、儲備 0.75 h：

```
$ python3 -m aviation_e6b_kit fuel --distance 240 --ground-speed 120 --burn 10
time_enroute=2:00
fuel_required=27.5
```

## API

| 函式 | 說明 |
|---|---|
| `normalize_heading(deg)` | 方向正規化到 [0, 360) |
| `wind_correction(course, tas, wind_dir, wind_speed)` | 風修正角、航向、地速（dict） |
| `heading_to_track(heading, tas, wind_dir, wind_speed)` | 航跡、地速、漂移角（dict） |
| `wind_components(runway, wind_dir, wind_speed)` | 頂風/側風分量（dict） |
| `pressure_altitude(elev_ft, inhg)` / `pressure_altitude_hpa(elev_ft, qnh)` | 氣壓高度 |
| `isa_temperature_c(pa_ft)` | ISA 標準溫度 |
| `density_altitude(pa_ft, oat_c)` | 密度高度 |
| `density_ratio(pa_ft, oat_c)` | 空氣密度比 σ |
| `true_airspeed(cas_kt, pa_ft, oat_c)` | 真空速估算 |
| `tas_rule_of_thumb(cas_kt, alt_ft)` | 經驗法真空速 |
| `mach_number(tas_kt, oat_c)` | 馬赫數 |
| `time_enroute_hours(nm, kt)` / `distance_nm(kt, h)` / `ground_speed_kt(nm, h)` | 時間/距離/地速 |
| `fuel_required(h, burn, reserve_h=0)` | 含儲備燃油需求 |
| `fuel_burn_rate(fuel, h)` | 平均油耗率 |
| `endurance_hours(fuel, burn, reserve_h=0)` | 扣除儲備後可用續航 |
| `range_nm(kt, fuel, burn, reserve_h=0)` | 航程 |
| `format_duration(h)` | 小時格式化為 `H:MM` |
| `top_of_descent_distance_nm(ft, fpm, kt)` | 下降頂點距離 |
| `standard_rate_bank_angle(tas_kt, rate=3)` | 標準轉彎率坡度 |
| `convert(value, from_unit, to_unit)` | 單位換算 |
| `main(argv=None)` | CLI 入口，回傳結束碼 |

輸入不合法（負速度、側風大於真空速無法保持航線、燃油不足以涵蓋儲備、單位類別不符等）時拋出 `ValueError`；CLI 攔截後印出 `error: ...` 並以結束碼 2 結束。

## 測試

```bash
python3 -m unittest -v
```

共 50 個 unittest 案例，涵蓋風三角正反算與往返一致性、跑道風分量、氣壓/密度高度、真空速、燃油與航程、單位換算及 CLI 輸出與錯誤碼。

## 授權條款

MIT，見 [LICENSE](LICENSE)。
