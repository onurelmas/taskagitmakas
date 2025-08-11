from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.button import Button
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.popup import Popup
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.graphics import Rectangle, Color, Line
from kivy.properties import ListProperty, NumericProperty, StringProperty, ObjectProperty
from kivy.animation import Animation
import random
from collections import Counter


class WinnerPopup(Popup):
    def __init__(self, winner_image, winner_name, **kwargs):
        super(WinnerPopup, self).__init__(**kwargs)
        self.title = ""
        self.title_align = 'center'
        self.separator_height = 0
        self.size_hint = (None, None)
        self.size = (400, 300)
        self.auto_dismiss = True  # Arka plana tıklayınca otomatik kapanma
        self.overlay_color = (0, 0, 0, 0.1)

        content = BoxLayout(orientation='vertical', padding=30, spacing=40)
        self.content = content

        self.winner_img = Image(
            source=winner_image,
            size_hint=(None, None),
            size=(150, 150),
            allow_stretch=True,
            keep_ratio=True,
            pos_hint={'center_x': 0.5}
        )
        content.add_widget(self.winner_img)

        text_container = BoxLayout(orientation='vertical')
        self.winner_label = Label(
            text=f"{winner_name} kazandı!",
            font_size=42,
            bold=True,
            color=(1, 1, 1, 0.8),
            halign='center',
            valign='middle'
        )
        text_container.add_widget(self.winner_label)
        content.add_widget(text_container)

        # Tüm popup'ı tıklanabilir yap
        self.bind(on_touch_down=self.dismiss_popup)

    def dismiss_popup(self, instance, touch):
        """Herhangi bir yere tıklandığında popup'ı kapat"""
        self.dismiss()
        return True  # Olayın yayılmasını durdur


class Explosion(Image):
    def __init__(self, pos, **kwargs):
        super(Explosion, self).__init__(**kwargs)
        self.source = 'explosion.png'
        self.size = (100, 100)
        self.center = pos
        self.opacity = 1

        # Animasyonu başlat
        anim = Animation(opacity=0.6, duration=0.4)
        anim.bind(on_complete=self.remove_explosion)
        Clock.schedule_once(lambda dt: anim.start(self), 0.4)

    def remove_explosion(self, *args):
        if self.parent:
            self.parent.remove_widget(self)


class ChoiceItem(Widget):
    velocity = ListProperty([0, 0])
    score = NumericProperty(0)
    name = StringProperty("")
    item_image = ObjectProperty(None)

    def __init__(self, image_source, name, **kwargs):
        super(ChoiceItem, self).__init__(**kwargs)
        self.image_source = image_source
        self.name = name
        self.size = (50, 50)

        with self.canvas:
            Color(1, 1, 1, 1)
            self.item_image = Rectangle(
                source=self.image_source,
                pos=self.pos,
                size=self.size
            )
        self.bind(pos=self.update_item_image_pos, size=self.update_item_image_pos)

    def update_item_image_pos(self, *args):
        self.item_image.pos = self.pos
        self.item_image.size = self.size

    def move(self):
        self.pos = (self.x + self.velocity[0], self.y + self.velocity[1])

    def bounce(self, boundary_coords):
        min_x, max_x, min_y, max_y = boundary_coords

        if self.x < min_x:
            self.x = min_x
            self.velocity[0] *= -1
        elif self.x + self.width > max_x:
            self.x = max_x - self.width
            self.velocity[0] *= -1

        if self.y < min_y:
            self.y = min_y
            self.velocity[1] *= -1
        elif self.y + self.height > max_y:
            self.y = max_y - self.height
            self.velocity[1] *= -1


class GameArea(Widget):
    def __init__(self, **kwargs):
        super(GameArea, self).__init__(**kwargs)
        self.choice_items = []
        self.explosions = []
        self.game_active = False
        self.game_clock_event = None
        self.padding = 10
        self.line_width = 2
        self.winner_popup = None

        self.transformation_rules = {
            ('paper.png', 'scissors.png'): 'scissors.png',
            ('scissors.png', 'paper.png'): 'scissors.png',
            ('stone.png', 'scissors.png'): 'stone.png',
            ('scissors.png', 'stone.png'): 'stone.png',
            ('paper.png', 'stone.png'): 'paper.png',
            ('stone.png', 'paper.png'): 'paper.png'
        }

        self.item_names = {
            'stone.png': 'Taş',
            'paper.png': 'Kağıt',
            'scissors.png': 'Makas'
        }

        with self.canvas.before:
            Color(1, 1, 1, 1)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)

            Color(0, 0, 0, 1)
            self.line_left = Line(width=self.line_width)
            self.line_right = Line(width=self.line_width)
            self.line_bottom = Line(width=self.line_width)
            self.line_top = Line(width=self.line_width)

        self.bind(pos=self.update_graphics, size=self.update_graphics)
        self.update_graphics()

    def update_graphics(self, *args):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size

        x, y = self.pos
        w, h = self.size
        p = self.padding
        lw = self.line_width / 2

        left = x + p
        right = x + w - p
        bottom = y + p
        top = y + h - p

        self.line_left.points = [
            left + lw, bottom + lw,
            left + lw, top - lw
        ]

        self.line_right.points = [
            right - lw, bottom + lw,
            right - lw, top - lw
        ]

        self.line_bottom.points = [
            left + lw, bottom + lw,
            right - lw, bottom + lw
        ]

        self.line_top.points = [
            left + lw, top - lw,
            right - lw, top - lw
        ]

    def get_boundary(self):
        x, y = self.pos
        w, h = self.size
        p = self.padding

        min_x = x + p
        max_x = x + w - p
        min_y = y + p
        max_y = y + h - p

        return (min_x, max_x, min_y, max_y)

    def start_game(self):
        if self.game_clock_event:
            self.game_clock_event.cancel()

        self.clear_widgets()
        self.choice_items = []
        self.explosions = []
        self.game_active = True

        if self.winner_popup:
            self.winner_popup.dismiss()
            self.winner_popup = None

        item_data = [
            {'image': 'stone.png', 'name': 'Taş', 'display_key': 'stone.png'},
            {'image': 'paper.png', 'name': 'Kağıt', 'display_key': 'paper.png'},
            {'image': 'scissors.png', 'name': 'Makas', 'display_key': 'scissors.png'}
        ]

        initial_item_counts = {
            'stone.png': 10,
            'paper.png': 10,
            'scissors.png': 10
        }

        boundary = self.get_boundary()
        min_x_bound, max_x_bound, min_y_bound, max_y_bound = boundary

        for data in item_data:
            for _ in range(initial_item_counts[data['display_key']]):
                item = ChoiceItem(image_source=data['image'], name=data['name'])
                item.display_key = data['display_key']

                pos_x = random.uniform(
                    min_x_bound,
                    max_x_bound - item.width
                )
                pos_y = random.uniform(
                    min_y_bound,
                    max_y_bound - item.height
                )
                item.pos = (pos_x, pos_y)

                item.velocity = [
                    random.choice([-4, -3, 3, 4]),
                    random.choice([-4, -3, 3, 4])
                ]

                self.add_widget(item)
                self.choice_items.append(item)

        self.game_clock_event = Clock.schedule_interval(self.update, 1 / 60)

    def is_colliding(self, item1, item2):
        return item1.collide_widget(item2)

    def show_explosion(self, pos):
        explosion = Explosion(pos)
        self.add_widget(explosion)
        self.explosions.append(explosion)

    def transform_item(self, item, new_type):
        item.display_key = new_type
        item.name = self.item_names[new_type]
        item.image_source = new_type

        item.canvas.clear()
        with item.canvas:
            Color(1, 1, 1, 1)
            item.item_image = Rectangle(
                source=new_type,
                pos=item.pos,
                size=item.size
            )
        item.bind(pos=item.update_item_image_pos, size=item.update_item_image_pos)

    def show_winner_popup(self, winner_type):
        """Show winner popup in the center of the screen"""
        if not self.winner_popup:
            self.winner_popup = WinnerPopup(
                winner_image=winner_type,
                winner_name=self.item_names[winner_type]
            )
            self.winner_popup.bind(on_dismiss=self.clear_winner_popup)
            self.winner_popup.open()

    def clear_winner_popup(self, instance):
        self.winner_popup = None

    def update(self, dt):
        if not self.game_active:
            return

        boundary = self.get_boundary()

        for item in self.choice_items:
            item.move()
            item.bounce(boundary)

        current_items = list(self.choice_items)
        for i in range(len(current_items)):
            item_a = current_items[i]

            for j in range(i + 1, len(current_items)):
                item_b = current_items[j]

                if self.is_colliding(item_a, item_b):
                    collision_x = (item_a.center_x + item_b.center_x) / 2
                    collision_y = (item_a.center_y + item_b.center_y) / 2
                    self.show_explosion((collision_x, collision_y))

                    if item_a.display_key != item_b.display_key:
                        key = (item_a.display_key, item_b.display_key)
                        if key in self.transformation_rules:
                            new_type = self.transformation_rules[key]
                            self.transform_item(item_a, new_type)
                            self.transform_item(item_b, new_type)

                    dx = item_a.center_x - item_b.center_x
                    dy = item_a.center_y - item_b.center_y

                    if dx == 0 and dy == 0:
                        dx = random.uniform(-1, 1)
                        dy = random.uniform(-1, 1)
                        if dx == 0 and dy == 0:
                            dx = 1

                    overlap_x = (item_a.width / 2 + item_b.width / 2) - abs(dx)
                    overlap_y = (item_a.height / 2 + item_b.height / 2) - abs(dy)

                    if overlap_x > 0 and overlap_y > 0:
                        norm_x, norm_y = dx, dy
                        length = (norm_x ** 2 + norm_y ** 2) ** 0.5
                        if length > 0:
                            norm_x /= length
                            norm_y /= length

                        separation = 0.5 * min(overlap_x, overlap_y)
                        item_a.x += norm_x * separation
                        item_a.y += norm_y * separation
                        item_b.x -= norm_x * separation
                        item_b.y -= norm_y * separation

                        rel_vel_x = item_a.velocity[0] - item_b.velocity[0]
                        rel_vel_y = item_a.velocity[1] - item_b.velocity[1]

                        vel_along_normal = rel_vel_x * norm_x + rel_vel_y * norm_y

                        if vel_along_normal > 0:
                            continue

                        restitution = 1.0
                        impulse = -(1 + restitution) * vel_along_normal
                        impulse /= 2

                        item_a.velocity[0] += impulse * norm_x
                        item_a.velocity[1] += impulse * norm_y
                        item_b.velocity[0] -= impulse * norm_x
                        item_b.velocity[1] -= impulse * norm_y


class GameApp(App):

    def build(self):
        main_layout = BoxLayout(
            orientation='vertical',
            padding=10,
            spacing=10
        )

        self.score_panel = BoxLayout(
            size_hint=(1, None),
            height=50,
            orientation='horizontal',
            padding=10,
            spacing=20
        )
        with self.score_panel.canvas.before:
            Color(0.1, 0.1, 0.3, 1)
            self.score_panel_bg = Rectangle(
                pos=self.score_panel.pos,
                size=self.score_panel.size
            )
        self.score_panel.bind(pos=self.update_rect, size=self.update_rect)

        self.score_labels = {}
        item_image_sources = ['stone.png', 'paper.png', 'scissors.png']
        item_names_for_display = ['Taş', 'Kağıt', 'Makas']

        for i, name in enumerate(item_names_for_display):
            image_key = item_image_sources[i]
            box = BoxLayout(orientation='horizontal', spacing=5)
            label_name = Label(
                text=f"{name}:",
                font_size=28,
                color=(1, 1, 1, 1),
                halign='left',
                size_hint_x=0.7
            )
            label_score = Label(
                text="0",
                font_size=28,
                bold=True,
                color=(1, 1, 0, 1),
                size_hint_x=0.3
            )
            box.add_widget(label_name)
            box.add_widget(label_score)
            self.score_panel.add_widget(box)
            self.score_labels[image_key] = label_score

        main_layout.add_widget(self.score_panel)

        self.game_area = GameArea()
        main_layout.add_widget(self.game_area)

        button_layout = BoxLayout(
            size_hint=(1, None),
            height=70,
            padding=(10, 10, 10, 10),
            spacing=10
        )

        start_btn = Button(
            text="Yeni Oyun Başlat",
            font_size=32,
            background_color=(0.2, 0.6, 1, 1),
            size_hint=(1, 1)
        )
        start_btn.bind(on_press=self.start_game_button_pressed)

        button_layout.add_widget(start_btn)

        main_layout.add_widget(button_layout)

        return main_layout

    def update_rect(self, instance, value):
        if instance.canvas.before and len(instance.canvas.before.children) > 1:
            graphic_element = instance.canvas.before.children[1]
            if isinstance(graphic_element, Rectangle):
                graphic_element.pos = instance.pos
                graphic_element.size = instance.size
        elif hasattr(instance, 'bg_rect'):
            instance.bg_rect.pos = instance.pos
            instance.bg_rect.size = instance.size

    def start_game_button_pressed(self, instance):
        self.game_over = False
        self.game_area.start_game()
        for key in self.score_labels:
            self.score_labels[key].text = "0"
        Clock.schedule_interval(self.update_scores_display, 0.1)

    def update_scores_display(self, dt):
        if self.game_area.game_active and self.game_area.choice_items:
            item_counts = Counter(item.display_key for item in self.game_area.choice_items)
            for display_key, count in item_counts.items():
                if display_key in self.score_labels:
                    self.score_labels[display_key].text = str(count)

            for key in self.score_labels:
                if key not in item_counts:
                    self.score_labels[key].text = "0"

            for display_key, count in item_counts.items():
                if count >= 30 and not self.game_over:
                    self.game_area.show_winner_popup(display_key)
                    self.game_over = True

if __name__ == '__main__':
    GameApp().run()