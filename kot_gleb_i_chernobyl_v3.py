import tkinter as tk
import random
import math

# КОТ ГЛЕБ И ЧЕРНОБЫЛЬ
# Управление: WASD или стрелки. Собери 5 деталей и доберись до выхода.
# Никаких дополнительных библиотек не требуется — используется Tkinter.

WIDTH, HEIGHT = 900, 600
CELL = 40
PLAYER_SPEED = 4
TOTAL_PARTS = 5

class Game:
    def __init__(self, root):
        self.root = root
        self.root.title("Кот Глеб и Чернобыль")
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT,
                                bg="#18251e", highlightthickness=0)
        self.canvas.pack()
        self.canvas.focus_set()
        self.keys = set()
        self.root.bind_all("<KeyPress>", self.key_down)
        self.root.bind_all("<KeyRelease>", self.key_up)
        self.root.bind_all("<space>", self.space)
        self.state = "menu"
        self.root.after(16, self.loop)
        self.draw_menu()

    def key_down(self, event):
        self.keys.add(event.keysym.lower())

    def key_up(self, event):
        self.keys.discard(event.keysym.lower())

    def space(self, event):
        if self.state in ("menu", "won", "lost", "home"):
            self.start()

    def draw_menu(self):
        self.canvas.delete("all")
        self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#18251e", outline="")
        self.canvas.create_text(WIDTH//2, 145, text="КОТ ГЛЕБ", fill="#f4d35e",
                                font=("Arial", 42, "bold"))
        self.canvas.create_text(WIDTH//2, 198, text="И ЧЕРНОБЫЛЬ", fill="#e8eee9",
                                font=("Arial", 29, "bold"))
        self.draw_cat(WIDTH//2, 310)
        self.canvas.create_text(WIDTH//2, 410,
            text="Глеб отправился исследовать заброшенный город.\n"
                 "Найди 5 деталей для радиоприёмника и доберись до автобуса!",
            fill="white", font=("Arial", 15), justify="center")
        self.canvas.create_text(WIDTH//2, 500, text="НАЖМИ ПРОБЕЛ, ЧТОБЫ ИГРАТЬ",
                                fill="#f4d35e", font=("Arial", 17, "bold"))
        self.canvas.create_text(WIDTH//2, 550, text="Движение: WASD или стрелки",
                                fill="#b9c7bd", font=("Arial", 12))

    def start(self):
        self.state = "playing"
        self.player = [90, 90]
        self.health = 3
        self.parts = 0
        self.message = ""
        self.message_timer = 0
        self.camera_x = 0
        self.camera_y = 0
        self.world_w = 1500
        self.world_h = 1100
        self.zones = [
            (330, 170, 115, 75), (650, 390, 140, 90),
            (1080, 220, 150, 100), (1190, 790, 140, 100),
            (420, 850, 150, 100)
        ]
        # Координаты выхода задаём ДО случайной расстановки деталей.
        self.exit = (1410, 1010)
        self.obstacles = [
            (220, 100, 300, 145), (500, 280, 590, 340),
            (850, 100, 940, 180), (250, 550, 370, 650),
            (700, 730, 820, 820), (1030, 500, 1140, 610),
            (80, 850, 190, 950), (1280, 80, 1390, 180)
        ]
        # Каждый запуск детали появляются в новых случайных местах.
        # Выбираем точки вне зданий, опасных зон, выхода и стартовой площадки.
        self.collectibles = []
        attempts = 0
        while len(self.collectibles) < TOTAL_PARTS and attempts < 5000:
            attempts += 1
            x = random.randint(90, self.world_w - 90)
            y = random.randint(90, self.world_h - 90)
            if self.blocked(x, y):
                continue
            if math.hypot(x - 90, y - 90) < 180:
                continue
            if math.hypot(x - self.exit[0], y - self.exit[1]) < 100:
                continue
            if any(((x-zx)/rx)**2 + ((y-zy)/ry)**2 < 1.5
                   for zx, zy, rx, ry in self.zones):
                continue
            if any(math.hypot(x-item[0], y-item[1]) < 130
                   for item in self.collectibles):
                continue
            self.collectibles.append([x, y, False])
        self.mutants = [
            [550, 500, 1.5, 0], [990, 820, -1.3, 0], [1260, 350, 1.2, 0]
        ]
        self.draw_world()

    def draw_cat(self, x, y):
        c = self.canvas
        # Мультяшный кот в зелёной куртке
        c.create_oval(x-24, y-18, x+24, y+25, fill="#e7e0cc", outline="#202820", width=2)
        c.create_polygon(x-22, y-5, x-20, y-36, x-2, y-22,
                         fill="#e7e0cc", outline="#202820", width=2)
        c.create_polygon(x+22, y-5, x+20, y-36, x+2, y-22,
                         fill="#e7e0cc", outline="#202820", width=2)
        c.create_oval(x-12, y-5, x-5, y+3, fill="#17251d", outline="")
        c.create_oval(x+5, y-5, x+12, y+3, fill="#17251d", outline="")
        c.create_oval(x-3, y+5, x+3, y+10, fill="#d97979", outline="")
        c.create_arc(x-9, y+6, x+9, y+18, start=200, extent=140,
                     style="arc", outline="#202820", width=2)
        c.create_oval(x-18, y+19, x+18, y+47, fill="#477b50", outline="#202820", width=2)

    def draw_world(self):
        c = self.canvas
        c.delete("all")
        c.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#26372b", outline="")
        # Дороги и трава
        for x in range(-int(self.camera_x) % 160, WIDTH, 160):
            c.create_line(x, 0, x, HEIGHT, fill="#304632", width=2)
        for y in range(-int(self.camera_y) % 160, HEIGHT, 160):
            c.create_line(0, y, WIDTH, y, fill="#304632", width=2)

        def screen(x, y):
            return x-self.camera_x, y-self.camera_y

        # Заброшенные здания
        for x1, y1, x2, y2 in self.obstacles:
            sx, sy = screen(x1, y1)
            ex, ey = screen(x2, y2)
            c.create_rectangle(sx, sy, ex, ey, fill="#59645a",
                               outline="#aab3a4", width=3)
            c.create_rectangle(sx+12, sy+12, ex-12, ey-12,
                               outline="#3a453c", width=2)
            for wx in range(int(sx+25), int(ex-10), 35):
                c.create_rectangle(wx, sy+25, wx+14, sy+48,
                                   fill="#26332c", outline="")

        # Опасные зоны — их нужно обходить
        for x, y, rx, ry in self.zones:
            sx, sy = screen(x, y)
            c.create_oval(sx-rx, sy-ry, sx+rx, sy+ry,
                          fill="#687d38", stipple="gray50",
                          outline="#d5df65", width=2)
            c.create_text(sx, sy, text="⚠", fill="#f2e85c",
                          font=("Arial", 25, "bold"))

        # Выходной автобус
        ex, ey = screen(*self.exit)
        c.create_rectangle(ex-38, ey-22, ex+38, ey+22,
                           fill="#d6b84b", outline="#fff0a6", width=3)
        c.create_text(ex, ey, text="ВЫХОД", fill="#202820",
                      font=("Arial", 10, "bold"))

        # Детали
        for x, y, taken in self.collectibles:
            if not taken:
                sx, sy = screen(x, y)
                c.create_oval(sx-12, sy-12, sx+12, sy+12,
                              fill="#70d6d0", outline="white", width=2)
                c.create_text(sx, sy, text="⚙", fill="#183d3a",
                              font=("Arial", 14, "bold"))

        # Мультяшные существа, от которых нужно держаться подальше
        for x, y, _, _ in self.mutants:
            sx, sy = screen(x, y)
            c.create_oval(sx-18, sy-18, sx+18, sy+18,
                          fill="#8c7bb5", outline="#d6c8ff", width=2)
            c.create_oval(sx-8, sy-5, sx-3, sy, fill="white", outline="")
            c.create_oval(sx+3, sy-5, sx+8, sy, fill="white", outline="")
            c.create_text(sx, sy+9, text="•", fill="#241d35",
                          font=("Arial", 15, "bold"))

        px, py = screen(*self.player)
        self.draw_cat(px, py-8)

        # Интерфейс
        c.create_rectangle(10, 10, 280, 76, fill="#142019",
                           outline="#82947f", width=2)
        c.create_text(24, 25, anchor="w",
                      text=f"Детали: {self.parts}/{TOTAL_PARTS}",
                      fill="white", font=("Arial", 14, "bold"))
        c.create_text(24, 53, anchor="w",
                      text=f"Жизни: {'♥ ' * self.health}",
                      fill="#ff7777", font=("Arial", 14, "bold"))
        c.create_text(WIDTH-12, 18, anchor="ne",
                      text="WASD / стрелки — движение",
                      fill="white", font=("Arial", 10))
        if self.message_timer > 0:
            c.create_text(WIDTH//2, 105, text=self.message,
                          fill="#fff3a6", font=("Arial", 16, "bold"))

    def blocked(self, x, y):
        # Коллизия с постройками
        for x1, y1, x2, y2 in self.obstacles:
            if x1-22 < x < x2+22 and y1-22 < y < y2+22:
                return True
        return False

    def loop(self):
        if self.state == "bus_arriving":
            self.bus_timer += 1
            self.bus_x = max(WIDTH // 2 + 95, self.bus_x - 5)
            self.draw_bus_scene()
            if self.bus_x <= WIDTH // 2 + 95 and self.bus_timer > 100:
                self.state = "home"
                self.draw_home_scene()
        elif self.state == "playing":
            dx = dy = 0
            if "a" in self.keys or "left" in self.keys: dx -= PLAYER_SPEED
            if "d" in self.keys or "right" in self.keys: dx += PLAYER_SPEED
            if "w" in self.keys or "up" in self.keys: dy -= PLAYER_SPEED
            if "s" in self.keys or "down" in self.keys: dy += PLAYER_SPEED
            if dx and dy:
                dx *= 0.707
                dy *= 0.707

            nx = max(22, min(self.world_w-22, self.player[0]+dx))
            ny = max(22, min(self.world_h-22, self.player[1]+dy))
            if not self.blocked(nx, self.player[1]): self.player[0] = nx
            if not self.blocked(self.player[0], ny): self.player[1] = ny

            # Опасные зоны постепенно отнимают жизнь, если долго стоять внутри
            for x, y, rx, ry in self.zones:
                if ((self.player[0]-x)/rx)**2 + ((self.player[1]-y)/ry)**2 < 1:
                    self.health -= 1
                    self.player = [90, 90]
                    self.message = "Глеб попал в опасную зону! Будь осторожнее."
                    self.message_timer = 100
                    break

            # Сбор деталей
            for item in self.collectibles:
                if not item[2] and math.hypot(self.player[0]-item[0],
                                               self.player[1]-item[1]) < 28:
                    item[2] = True
                    self.parts += 1
                    self.message = "Отлично! Найдена деталь радиоприёмника."
                    self.message_timer = 90

            # Движение существ по небольшому маршруту
            for m in self.mutants:
                m[0] += m[2]
                m[3] += 1
                if m[3] > 100:
                    m[2] *= -1
                    m[3] = 0
                if math.hypot(self.player[0]-m[0], self.player[1]-m[1]) < 30:
                    self.health -= 1
                    self.player = [90, 90]
                    self.message = "Существо напугало Глеба! Попробуй ещё раз."
                    self.message_timer = 100

            if self.health <= 0:
                self.state = "lost"
                self.end_screen(False)
            elif math.hypot(self.player[0]-self.exit[0],
                            self.player[1]-self.exit[1]) < 48:
                if self.parts >= TOTAL_PARTS:
                    self.state = "bus_arriving"
                    self.bus_x = WIDTH + 130
                    self.bus_y = HEIGHT // 2 + 65
                    self.bus_timer = 0
                    self.draw_bus_scene()
                else:
                    self.message = f"Нужно найти ещё {TOTAL_PARTS-self.parts} деталей!"
                    self.message_timer = 80

            self.camera_x = max(0, min(self.world_w-WIDTH, self.player[0]-WIDTH/2))
            self.camera_y = max(0, min(self.world_h-HEIGHT, self.player[1]-HEIGHT/2))
            if self.message_timer > 0: self.message_timer -= 1
            self.draw_world()

        self.root.after(16, self.loop)

    def draw_bus_scene(self):
        """Сцена приезда автобуса и посадки кота Глеба."""
        c = self.canvas
        c.delete("all")
        c.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#7d9b83", outline="")
        c.create_rectangle(0, 390, WIDTH, HEIGHT, fill="#39483d", outline="")
        c.create_rectangle(0, 365, WIDTH, 390, fill="#b4a77b", outline="")
        # Заброшенный город на заднем плане
        for bx, by, bw, bh in [(70, 210, 130, 155), (260, 165, 150, 200),
                               (650, 220, 120, 145), (790, 180, 95, 185)]:
            c.create_rectangle(bx, by, bx+bw, by+bh, fill="#59645a",
                               outline="#303b32", width=3)
            for wx in range(bx+18, bx+bw-12, 38):
                c.create_rectangle(wx, by+28, wx+17, by+55,
                                   fill="#26332c", outline="")
        # Автобус подъезжает справа
        bx = self.bus_x
        by = self.bus_y
        c.create_rectangle(bx-105, by-72, bx+105, by+35,
                           fill="#e1c34f", outline="#302d20", width=4)
        c.create_rectangle(bx-80, by-58, bx+82, by-15,
                           fill="#9fc4c6", outline="#302d20", width=3)
        c.create_rectangle(bx+65, by-8, bx+98, by+25,
                           fill="#b3d3d2", outline="#302d20", width=2)
        c.create_oval(bx-72, by+20, bx-30, by+62,
                      fill="#202020", outline="#d9d9d9", width=3)
        c.create_oval(bx+45, by+20, bx+87, by+62,
                      fill="#202020", outline="#d9d9d9", width=3)
        c.create_text(bx, by-38, text="АВТОБУС", fill="#263027",
                      font=("Arial", 13, "bold"))
        # Глеб стоит рядом, затем заходит в автобус (после паузы сцена сменится)
        if self.bus_timer < 65:
            self.draw_cat(350, 390)
            c.create_text(350, 455, text="Кот Глеб", fill="white",
                          font=("Arial", 13, "bold"))
        else:
            c.create_text(350, 390, text="Глеб заходит в автобус...",
                          fill="white", font=("Arial", 17, "bold"))
        c.create_text(WIDTH//2, 70, text="Автобус приехал за Глебом!",
                      fill="#fff4b0", font=("Arial", 25, "bold"))

    def draw_home_scene(self):
        c = self.canvas
        c.delete("all")
        c.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#1c3028", outline="")
        c.create_text(WIDTH//2, 190, text="🏡", fill="white",
                      font=("Arial", 75))
        c.create_text(WIDTH//2, 300, text="ТЫ УЕХАЛ ДОМОЙ",
                      fill="#f4d35e", font=("Arial", 34, "bold"))
        c.create_text(WIDTH//2, 365,
                      text="Кот Глеб благополучно вернулся домой.",
                      fill="white", font=("Arial", 17))
        c.create_text(WIDTH//2, 475,
                      text="НАЖМИ ПРОБЕЛ, ЧТОБЫ ИГРАТЬ СНОВА",
                      fill="#f4d35e", font=("Arial", 16, "bold"))

    def end_screen(self, won):
        self.canvas.delete("all")
        self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#18251e", outline="")
        title = "МИССИЯ ВЫПОЛНЕНА!" if won else "ИГРА ОКОНЧЕНА"
        subtitle = ("Глеб собрал детали и смог связаться с помощью!"
                    if won else "Глебу не удалось закончить исследование.")
        self.canvas.create_text(WIDTH//2, 210, text=title,
                                fill="#f4d35e" if won else "#ff8b8b",
                                font=("Arial", 34, "bold"))
        self.canvas.create_text(WIDTH//2, 280, text=subtitle,
                                fill="white", font=("Arial", 16))
        self.canvas.create_text(WIDTH//2, 360,
                                text=f"Собрано деталей: {self.parts}/{TOTAL_PARTS}",
                                fill="#c8d5c9", font=("Arial", 16))
        self.canvas.create_text(WIDTH//2, 460,
                                text="НАЖМИ ПРОБЕЛ, ЧТОБЫ СЫГРАТЬ СНОВА",
                                fill="#f4d35e", font=("Arial", 16, "bold"))

if __name__ == "__main__":
    root = tk.Tk()
    game = Game(root)
    root.mainloop()
