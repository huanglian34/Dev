import flet as ft

def main(page: ft.Page):
    page.title = "Card Test"
    page.window_width = 800
    page.window_height = 600
    
    def _create_data_card(title, value_label):
        """Create a data card with title and value with hover effects"""
        # Create container for hover effect
        container = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(title, size=12, weight=ft.FontWeight.W_600, color=ft.Colors.BLUE_800),
                    value_label,
                ],
                spacing=5,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER
            ),
            padding=12,
            width=150,
            height=85,
            border_radius=8,
            animate_scale=ft.Animation(300, ft.AnimationCurve.EASE_IN_OUT),
        )
        
        # Create card with hover effects
        card = ft.Card(
            content=container,
            elevation=3,
            surface_tint_color=ft.Colors.BLUE_50,
        )
        
        # Add mouse event handlers for hover effects
        def on_hover(e):
            if e.data == "true":  # Mouse enter
                container.scale = 1.05
                card.elevation = 8
                container.border = ft.border.all(2, ft.Colors.BLUE_300)
            else:  # Mouse leave
                container.scale = 1.0
                card.elevation = 3
                container.border = None
            page.update()
        
        card.on_hover = on_hover
        return card
    
    # Create test labels
    test_label1 = ft.Text("12.5 V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
    test_label2 = ft.Text("2.3 A", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_600)
    test_label3 = ft.Text("25.5 ℃", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_600)
    
    # Create cards
    card1 = _create_data_card("电压", test_label1)
    card2 = _create_data_card("电流", test_label2)
    card3 = _create_data_card("温度", test_label3)
    
    # Create grid view
    grid = ft.GridView(
        controls=[card1, card2, card3],
        expand=True,
        runs_count=0,
        max_extent=180,
        spacing=12,
        run_spacing=12,
        child_aspect_ratio=1.6
    )
    
    page.add(grid)

if __name__ == "__main__":
    ft.app(target=main)