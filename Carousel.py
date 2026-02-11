import tkinter as tk
import time

class ModernCarousel:
    def __init__(self, root, symbols, width=420, height=220):
        self.root = root
        self.symbols = symbols
        self.width = width
        self.height = height
        self.delay = 3000
        self.auto_running = True

        self.root.configure(bg="#111")

        # ==== Canvas ====
        self.canvas = tk.Canvas(
            root,
            width=width,
            height=height,
            bg="#111",
            highlightthickness=0
        )
        self.canvas.pack(pady=20)

        # Duplicate edges for infinite loop
        self.slides = [symbols[-1]] + symbols + [symbols[0]]

        self.current_index = 1
        self.offset = -width

        self.container = tk.Frame(self.canvas, bg="#111")
        self.canvas_window = self.canvas.create_window(
            self.offset, 0, anchor="nw", window=self.container
        )

        self.slide_frames = []

        for sym in self.slides:
            frame = tk.Frame(
                self.container,
                width=width,
                height=height,
                bg="#1e1e1e",
                highlightthickness=0
            )
            frame.pack(side="left", padx=10)
            frame.pack_propagate(False)

            label = tk.Label(
                frame,
                text=sym,
                font=("Segoe UI Emoji", 72),
                fg="#00d4ff",
                bg="#1e1e1e"
            )
            label.pack(expand=True)

            self.slide_frames.append(frame)

        self.container.update_idletasks()
        self.canvas.config(scrollregion=self.canvas.bbox("all"))

        # ==== Navigation Dots ====
        self.dots_frame = tk.Frame(root, bg="#111")
        self.dots_frame.pack()

        self.dots = []
        for i in range(len(symbols)):
            dot = tk.Label(
                self.dots_frame,
                text="●",
                font=("Arial", 12),
                fg="#444",
                bg="#111"
            )
            dot.pack(side="left", padx=4)
            dot.bind("<Button-1>", lambda e, idx=i: self.go_to_slide(idx + 1))
            self.dots.append(dot)

        self.update_dots()

        # ==== Drag Support ====
        self.canvas.bind("<ButtonPress-1>", self.start_drag)
        self.canvas.bind("<B1-Motion>", self.dragging)
        self.canvas.bind("<ButtonRelease-1>", self.end_drag)

        self.start_x = 0
        self.drag_start_offset = 0
        self.last_drag_time = 0
        self.velocity = 0

        # ==== Pause on Hover ====
        self.canvas.bind("<Enter>", lambda e: self.pause())
        self.canvas.bind("<Leave>", lambda e: self.resume())

        # ==== Keyboard Support ====
        self.root.bind("<Left>", lambda e: self.prev_slide())
        self.root.bind("<Right>", lambda e: self.next_slide())

        self.auto_play()

    # =============================
    # Navigation
    # =============================
    def go_to_slide(self, index):
        self.current_index = index
        self.animate_to(-self.current_index * self.width)

    def next_slide(self):
        self.current_index += 1
        self.animate_to(-self.current_index * self.width)

    def prev_slide(self):
        self.current_index -= 1
        self.animate_to(-self.current_index * self.width)

    def animate_to(self, target):
        start = self.offset
        distance = target - start
        steps = 20
        step_size = distance / steps

        def slide(step=0):
            if step < steps:
                self.offset += step_size
                self.canvas.coords(self.canvas_window, self.offset, 0)
                self.root.after(15, lambda: slide(step + 1))
            else:
                self.offset = target
                self.canvas.coords(self.canvas_window, self.offset, 0)
                self.check_bounds()
                self.update_dots()

        slide()

    def check_bounds(self):
        if self.current_index == 0:
            self.current_index = len(self.symbols)
        elif self.current_index == len(self.symbols) + 1:
            self.current_index = 1

        self.offset = -self.current_index * self.width
        self.canvas.coords(self.canvas_window, self.offset, 0)

    # =============================
    # Auto Play
    # =============================
    def auto_play(self):
        if self.auto_running:
            self.next_slide()
        self.root.after(self.delay, self.auto_play)

    def pause(self):
        self.auto_running = False

    def resume(self):
        self.auto_running = True

    # =============================
    # Drag + Momentum Physics
    # =============================
    def start_drag(self, event):
        self.start_x = event.x
        self.drag_start_offset = self.offset
        self.last_drag_time = time.time()

    def dragging(self, event):
        dx = event.x - self.start_x
        now = time.time()
        dt = now - self.last_drag_time

        if dt > 0:
            self.velocity = dx / dt

        self.offset = self.drag_start_offset + dx
        self.canvas.coords(self.canvas_window, self.offset, 0)
        self.last_drag_time = now

    def end_drag(self, event):
        momentum_threshold = 1000

        if self.velocity > momentum_threshold:
            self.prev_slide()
        elif self.velocity < -momentum_threshold:
            self.next_slide()
        else:
            # Snap to nearest slide
            nearest = round(-self.offset / self.width)
            self.current_index = nearest
            self.animate_to(-self.current_index * self.width)

    # =============================
    # Dots Update
    # =============================
    def update_dots(self):
        for i, dot in enumerate(self.dots):
            if i == self.current_index - 1:
                dot.config(fg="#00d4ff")
            else:
                dot.config(fg="#444")


# =============================
# Run Example
# =============================
root = tk.Tk()
root.title("Modern Carousel")
root.geometry("500x350")
root.configure(bg="#111")

symbols = ["★", "♥", "♠", "♦", "♣"]

carousel = ModernCarousel(root, symbols)

root.mainloop()
