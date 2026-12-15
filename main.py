import flet as ft
import requests

# Fletのバージョン違い（Colors/colors, Icons/icons）を吸収
Colors = getattr(ft, "Colors", None) or getattr(ft, "colors")
Icons = getattr(ft, "Icons", None) or getattr(ft, "icons")

# 透明度付きカラー（Flet 0.80以降の定数名変更に対応するためHEXで定義）
WHITE_70 = "#B3FFFFFF"
WHITE_24 = "#3DFFFFFF"
BLACK_12 = "#1F000000"
BLACK_87 = "#DD000000"

AREA_URL = "https://www.jma.go.jp/bosai/common/const/area.json"
FORECAST_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/{code}.json"

# 気象庁の天気コード → 日本語表記・アイコン種別の対応表
WEATHER_INFO = {
    "100": ("晴", "sunny"),
    "101": ("晴時々曇", "sunny_cloudy"),
    "102": ("晴一時雨", "sunny_rain"),
    "103": ("晴時々雨", "sunny_rain"),
    "104": ("晴一時雪", "sunny_snow"),
    "110": ("晴のち時々曇", "sunny_cloudy"),
    "111": ("晴のち曇", "sunny_cloudy"),
    "112": ("晴のち一時雨", "sunny_rain"),
    "114": ("晴のち雨", "sunny_rain"),
    "200": ("曇", "cloudy"),
    "201": ("曇時々晴", "cloudy_sunny"),
    "202": ("曇一時雨", "cloudy_rain"),
    "203": ("曇時々雨", "cloudy_rain"),
    "204": ("曇一時雪", "cloudy_snow"),
    "210": ("曇のち時々晴", "cloudy_sunny"),
    "211": ("曇のち晴", "cloudy_sunny"),
    "212": ("曇のち一時雨", "cloudy_rain"),
    "214": ("曇のち雨", "cloudy_rain"),
    "300": ("雨", "rain"),
    "301": ("雨時々晴", "rain_sunny"),
    "302": ("雨時々止む", "rain"),
    "303": ("雨時々雪", "rain_snow"),
    "311": ("雨のち晴", "rain_sunny"),
    "313": ("雨のち曇", "rain"),
    "314": ("雨のち雪", "rain_snow"),
    "400": ("雪", "snow"),
    "401": ("雪時々晴", "snow"),
    "402": ("雪時々止む", "snow"),
    "411": ("雪のち晴", "snow"),
    "413": ("雪のち曇", "snow"),
}

# 一部の細分地域コードは親の気象台コードで予報JSONが配信されるため補正
CODE_ALIAS = {
    "014030": "014100",  # 十勝地方 -> 釧路・根室・十勝地方
    "460040": "460100",  # 奄美地方 -> 鹿児島県
}


def get_weather_label_and_type(code: str) -> tuple[str, str]:
    """天気コードから表示テキストとアイコン種別を返す"""
    if code in WEATHER_INFO:
        return WEATHER_INFO[code]
    prefix = code[:1] if code else ""
    fallback = {
        "1": ("晴", "sunny"),
        "2": ("曇", "cloudy"),
        "3": ("雨", "rain"),
        "4": ("雪", "snow"),
    }
    return fallback.get(prefix, (f"天気コード:{code}", "sunny_cloudy"))


def build_weather_icon(icon_type: str) -> ft.Control:
    """天気種別に応じたアイコンウィジェットを生成"""
    center = ft.Alignment(0, 0)
    if icon_type == "sunny":
        return ft.Container(
            content=ft.Icon(Icons.WB_SUNNY, color=Colors.ORANGE_600, size=48),
            height=56,
            alignment=center,
        )
    if icon_type == "sunny_cloudy":
        return ft.Stack(
            width=64,
            height=56,
            controls=[
                ft.Container(
                    content=ft.Icon(Icons.WB_SUNNY, color=Colors.ORANGE_600, size=42),
                    left=4,
                    top=2,
                ),
                ft.Container(
                    content=ft.Icon(Icons.CLOUD, color=Colors.GREY_400, size=34),
                    right=2,
                    bottom=2,
                ),
            ],
        )
    if icon_type == "sunny_rain":
        return ft.Stack(
            width=64,
            height=56,
            controls=[
                ft.Container(
                    content=ft.Icon(Icons.WB_SUNNY, color=Colors.ORANGE_600, size=42),
                    left=4,
                    top=2,
                ),
                ft.Container(
                    content=ft.Icon(Icons.UMBRELLA, color=Colors.TEAL_400, size=30),
                    right=4,
                    bottom=2,
                ),
            ],
        )
    if icon_type == "cloudy":
        return ft.Container(
            content=ft.Icon(Icons.CLOUD, color=Colors.GREY_500, size=48),
            height=56,
            alignment=center,
        )
    if icon_type == "cloudy_sunny":
        return ft.Stack(
            width=64,
            height=56,
            controls=[
                ft.Container(
                    content=ft.Icon(Icons.WB_SUNNY, color=Colors.ORANGE_500, size=34),
                    right=4,
                    top=2,
                ),
                ft.Container(
                    content=ft.Icon(Icons.CLOUD, color=Colors.GREY_500, size=42),
                    left=4,
                    bottom=2,
                ),
            ],
        )
    if icon_type in ("rain", "cloudy_rain", "rain_sunny", "rain_snow"):
        return ft.Container(
            content=ft.Icon(Icons.UMBRELLA, color=Colors.BLUE_600, size=48),
            height=56,
            alignment=center,
        )
    return ft.Container(
        content=ft.Icon(Icons.AC_UNIT, color=Colors.LIGHT_BLUE_400, size=48),
        height=56,
        alignment=center,
    )


def main(page: ft.Page):
    page.title = "天気予報アプリ"
    page.padding = 0
    page.bgcolor = Colors.BLUE_GREY_200
    page.window.width = 1100
    page.window.height = 750

    # 上部ナビゲーションバー
    page.appbar = ft.AppBar(
        leading=ft.Icon(Icons.WB_SUNNY, color=Colors.WHITE),
        leading_width=48,
        title=ft.Text("天気予報", color=Colors.WHITE, size=22, weight=ft.FontWeight.W_500),
        bgcolor=Colors.INDIGO_900,
        actions=[
            ft.IconButton(icon=Icons.MORE_HORIZ, icon_color=Colors.WHITE),
        ],
    )

    selected_area_text = ft.Text(
        "地域を選択してください",
        size=18,
        weight=ft.FontWeight.BOLD,
        color=Colors.BLUE_GREY_900,
    )
    forecast_row = ft.ResponsiveRow(spacing=16, run_spacing=16)

    def create_forecast_card(date_str: str, weather_code: str, temp_min: str, temp_max: str) -> ft.Container:
        label, icon_type = get_weather_label_and_type(weather_code)
        min_label = f"{temp_min}°C" if temp_min != "" else "°C"
        max_label = f"{temp_max}°C" if temp_max != "" else "°C"

        return ft.Container(
            col={"xs": 12, "sm": 6, "md": 4, "lg": 3},
            bgcolor=Colors.WHITE,
            border_radius=12,
            padding=ft.Padding(left=16, top=20, right=16, bottom=20),
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=6,
                color=BLACK_12,
                offset=ft.Offset(0, 2),
            ),
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
                controls=[
                    ft.Text(date_str, size=15, weight=ft.FontWeight.W_500, color=BLACK_87),
                    build_weather_icon(icon_type),
                    ft.Text(label, size=15, color=BLACK_87),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=8,
                        controls=[
                            ft.Text(min_label, size=14, color=Colors.BLUE_600),
                            ft.Text("/", size=14, color=Colors.GREY_600),
                            ft.Text(max_label, size=14, color=Colors.RED_600),
                        ],
                    ),
                ],
            ),
        )

    def load_forecast(area_code: str, area_name: str):
        selected_area_text.value = f"{area_name} ({area_code}) の天気予報"
        forecast_row.controls.clear()
        page.update()

        target_code = CODE_ALIAS.get(area_code, area_code)
        url = FORECAST_URL.format(code=target_code)

        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()

            # 週間天気予報（index 1）から7日分の天気・気温を取得
            weekly_series = data[1]["timeSeries"]
            weather_ts = weekly_series[0]
            temp_ts = weekly_series[1]

            dates = weather_ts["timeDefines"]
            weather_codes = weather_ts["areas"][0]["weatherCodes"]
            temps_min = temp_ts["areas"][0]["tempsMin"]
            temps_max = temp_ts["areas"][0]["tempsMax"]

            for i in range(len(dates)):
                date_str = dates[i][:10]  # "YYYY-MM-DD" 部分のみ抽出
                w_code = weather_codes[i] if i < len(weather_codes) else ""
                t_min = temps_min[i] if i < len(temps_min) else ""
                t_max = temps_max[i] if i < len(temps_max) else ""
                forecast_row.controls.append(
                    create_forecast_card(date_str, w_code, t_min, t_max)
                )

        except Exception as e:
            forecast_row.controls.append(
                ft.Container(
                    col=12,
                    bgcolor=Colors.WHITE,
                    padding=20,
                    border_radius=8,
                    content=ft.Text(f"天気情報の取得に失敗しました: {e}", color=Colors.RED_700),
                )
            )

        page.update()

    # 地域リスト（area.json）の取得とサイドバー構築
    sidebar_controls: list[ft.Control] = [
        ft.Container(
            padding=ft.Padding(left=16, top=12, right=16, bottom=12),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text("地域を選択", color=Colors.WHITE, size=14, weight=ft.FontWeight.BOLD),
                    ft.Icon(Icons.KEYBOARD_ARROW_DOWN, color=WHITE_70, size=18),
                ],
            ),
        ),
        ft.Divider(height=1, color=WHITE_24),
    ]

    try:
        area_res = requests.get(AREA_URL, timeout=10)
        area_res.raise_for_status()
        area_data = area_res.json()

        centers = area_data.get("centers", {})
        offices = area_data.get("offices", {})

        for center_code, center_info in centers.items():
            prefecture_tiles = []
            for office_code in center_info.get("children", []):
                office_info = offices.get(office_code)
                if not office_info:
                    continue
                office_name = office_info["name"]

                def on_select_area(e, code=office_code, name=office_name):
                    load_forecast(code, name)

                prefecture_tiles.append(
                    ft.ListTile(
                        title=ft.Text(office_name, color=Colors.WHITE, size=14),
                        subtitle=ft.Text(office_code, color=WHITE_70, size=12),
                        content_padding=ft.Padding(left=24, top=0, right=16, bottom=0),
                        on_click=on_select_area,
                    )
                )

            sidebar_controls.append(
                ft.ExpansionTile(
                    title=ft.Text(center_info["name"], color=Colors.WHITE, size=14),
                    subtitle=ft.Text(center_code, color=WHITE_70, size=12),
                    icon_color=Colors.WHITE,
                    collapsed_icon_color=WHITE_70,
                    controls=prefecture_tiles,
                )
            )
    except Exception as e:
        sidebar_controls.append(
            ft.Container(
                padding=16,
                content=ft.Text(f"地域リスト取得エラー:\n{e}", color=Colors.AMBER_200, size=12),
            )
        )

    sidebar = ft.Container(
        width=260,
        bgcolor=Colors.BLUE_GREY_600,
        content=ft.ListView(
            controls=sidebar_controls,
            expand=True,
            spacing=0,
        ),
    )

    main_content = ft.Container(
        expand=True,
        bgcolor=Colors.BLUE_GREY_200,
        padding=24,
        content=ft.Column(
            scroll=ft.ScrollMode.AUTO,
            spacing=16,
            controls=[
                ft.Row(
                    spacing=12,
                    controls=[
                        ft.IconButton(
                            icon=Icons.ARROW_BACK,
                            icon_size=18,
                            icon_color=Colors.BLUE_GREY_700,
                            bgcolor=Colors.BLUE_GREY_300,
                            tooltip="初期表示（東京都）に戻す",
                            on_click=lambda _: load_forecast("130000", "東京都"),
                        ),
                        selected_area_text,
                    ],
                ),
                forecast_row,
            ],
        ),
    )

    page.add(
        ft.Row(
            expand=True,
            spacing=0,
            controls=[sidebar, main_content],
        )
    )

    # 初期表示として東京都（130000）の予報を読み込む
    load_forecast("130000", "東京都")


if __name__ == "__main__":
    if hasattr(ft, "run"):
        ft.run(main)
    else:
        ft.app(target=main)