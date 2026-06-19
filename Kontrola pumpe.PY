import pygame as pg
import math

# =============================================================================
# DEO 1: KONSTANTE I PODESAVANJA
# =============================================================================

# --- Dimenzije prozora ---
WIDTH             = 480
HEIGHT            = 480
SIDE_PANEL_WIDTH  = 240
TOTAL_WIDTH       = WIDTH + SIDE_PANEL_WIDTH

# --- Mreza kotla ---
ROWS = 24
CELL = WIDTH // ROWS
FPS  = 30

# --- Boje ---
WHITE         = (255, 255, 255)
BLACK         = (0,   0,   0  )
RED           = (210, 40,  40 )
DARK_RED      = (139, 0,   0  )
YELLOW        = (255, 215, 0  )
ORANGE        = (255, 165, 0  )
BLUE          = (80,  130, 220)
BLUE_LIGHT    = (120, 170, 255)
BLUE_DARK     = (40,  80,  160)
STEAM_GREY    = (200, 210, 220)
STEAM_LIGHT   = (230, 235, 240)
METAL_DARK    = (50,  55,  60 )
METAL_LIGHT   = (80,  85,  90 )
DARK_GREY     = (30,  30,  35 )
PANEL_LINE    = (60,  60,  70 )
BUTTON_COLOR  = (70,  70,  80 )
BUTTON_HOVER  = (100, 100, 115)
BUTTON_ACTIVE = (50,  160, 80 )
BTN_GREEN     = (50,  140, 60 )
BTN_GREEN_H   = (70,  180, 80 )
BTN_RED       = (150, 40,  40 )
BTN_RED_H     = (200, 60,  60 )
LIGHT_BLUE    = (120, 170, 255)
GOLD          = (255, 200, 50 )
GREEN_OK      = (80,  200, 80 )
WARNING_ORANGE= (255, 160, 40 )
PUMP_BLUE     = (60,  120, 200)
TURBINE_GREY  = (120, 125, 130)
PIPE_GREY     = (90,  95,  100)

# --- Pragovi fazi skupova za nivo vode (%) ---
LEVEL_CRIT_LOW_END   = 0.15
LEVEL_LOW_CENTER       = 0.25
LEVEL_LOW_WIDTH        = 0.10
LEVEL_MID_CENTER       = 0.50
LEVEL_MID_WIDTH        = 0.15
LEVEL_HIGH_CENTER      = 0.75
LEVEL_HIGH_WIDTH       = 0.10
LEVEL_CRIT_HIGH_START  = 0.85

# --- Pragovi fazi skupova za brzinu promene nivoa (%/sek) ---
RATE_FAST_DROP_CENTER  = -4.0
RATE_SLOW_DROP_CENTER  = -1.5
RATE_STABLE_WIDTH      = 0.8
RATE_SLOW_RISE_CENTER  = 1.5
RATE_FAST_RISE_CENTER  = 4.0
RATE_SET_WIDTH         = 1.2

# --- Brzine pumpe za defazifikaciju (% maksimalne brzine) ---
PUMP_STOP   = 0.0
PUMP_SLOW   = 25.0
PUMP_MEDIUM = 55.0
PUMP_FAST   = 80.0
PUMP_MAX    = 100.0

# --- Ponasanje kotla ---
MAX_WATER_LEVEL    = 100.0
MIN_SAFE_LEVEL     = 20.0
MAX_SAFE_LEVEL     = 80.0
TARGET_LEVEL       = 50.0
NORMAL_CONSUMPTION = 1.2
HIGH_CONSUMPTION   = 2.5
PUMP_MAX_FLOW      = 3.0
LEAK_RATE          = 0.3

# --- Podesavanja grafika ---
MAX_HISTORY_POINTS = 120
ALARM_BLINK_SPEED  = 8

# --- Deterministicki parametri potrosnje ---
CONSUMPTION_PATTERN_FREQ = 0.02
CONSUMPTION_PATTERN_AMP  = 0.4


# =============================================================================
# DEO 2: FUZZY KONTROLER
# =============================================================================

class FuzzyController:
    def __init__(self):
        pass

    def fuzzify_level(self, level):
        l = max(0, min(level, 100)) / 100.0
        crit_low = max(0, 1 - l / LEVEL_CRIT_LOW_END)
        low      = max(0, 1 - abs(l - LEVEL_LOW_CENTER)  / LEVEL_LOW_WIDTH)
        mid      = max(0, 1 - abs(l - LEVEL_MID_CENTER)   / LEVEL_MID_WIDTH)
        high     = max(0, 1 - abs(l - LEVEL_HIGH_CENTER) / LEVEL_HIGH_WIDTH)
        crit_high= max(0, min(1, (l - LEVEL_CRIT_HIGH_START) / (1 - LEVEL_CRIT_HIGH_START)))
        return {
            'kritično_nizak': crit_low, 'nizak': low, 'srednji': mid,
            'visok': high, 'kritično_visok': crit_high
        }

    def fuzzify_rate(self, rate):
        r = max(-5, min(rate, 5))
        w = RATE_SET_WIDTH
        sw = RATE_STABLE_WIDTH
        fast_drop  = max(0, 1 - abs(r - RATE_FAST_DROP_CENTER)  / w)
        slow_drop  = max(0, 1 - abs(r - RATE_SLOW_DROP_CENTER)  / w)
        stable     = max(0, 1 - abs(r)                            / sw)
        slow_rise  = max(0, 1 - abs(r - RATE_SLOW_RISE_CENTER)   / w)
        fast_rise  = max(0, 1 - abs(r - RATE_FAST_RISE_CENTER)   / w)
        return {
            'brzo_pada': fast_drop, 'sporo_pada': slow_drop, 'stabilan': stable,
            'sporo_raste': slow_rise, 'brzo_raste': fast_rise
        }

    @staticmethod
    def fuzzy_and(a, b):
        return min(a, b)

    @staticmethod
    def fuzzy_or(a, b):
        return max(a, b)

    def apply_rules(self, fuzzy_level, fuzzy_rate):
        stop = slow = medium = fast = max_sp = 0.0
        max_sp = self.fuzzy_or(max_sp, fuzzy_level['kritično_nizak'])
        stop = self.fuzzy_or(stop, fuzzy_level['kritično_visok'])
        max_sp = self.fuzzy_or(max_sp, self.fuzzy_and(fuzzy_level['nizak'], fuzzy_rate['brzo_pada']))
        fast = self.fuzzy_or(fast, self.fuzzy_and(fuzzy_level['nizak'], fuzzy_rate['sporo_pada']))
        stop = self.fuzzy_or(stop, self.fuzzy_and(fuzzy_level['visok'], fuzzy_rate['brzo_raste']))
        slow = self.fuzzy_or(slow, self.fuzzy_and(fuzzy_level['visok'], fuzzy_rate['sporo_raste']))
        slow = self.fuzzy_or(slow, self.fuzzy_and(fuzzy_level['srednji'], fuzzy_rate['stabilan']))
        medium = self.fuzzy_or(medium, self.fuzzy_and(fuzzy_level['srednji'], fuzzy_rate['sporo_pada']))
        stop = self.fuzzy_or(stop, self.fuzzy_and(fuzzy_level['srednji'], fuzzy_rate['sporo_raste']))
        fast = self.fuzzy_or(fast, self.fuzzy_and(fuzzy_level['srednji'], fuzzy_rate['brzo_pada']))
        stop = self.fuzzy_or(stop, self.fuzzy_and(fuzzy_level['srednji'], fuzzy_rate['brzo_raste']))
        medium = self.fuzzy_or(medium, self.fuzzy_and(fuzzy_level['nizak'], fuzzy_rate['stabilan']))
        stop = self.fuzzy_or(stop, self.fuzzy_and(fuzzy_level['visok'], fuzzy_rate['stabilan']))
        slow = self.fuzzy_or(slow, self.fuzzy_and(fuzzy_level['nizak'], fuzzy_rate['sporo_raste']))
        stop = self.fuzzy_or(stop, self.fuzzy_and(fuzzy_level['visok'], fuzzy_rate['sporo_pada']))
        return {'stop': stop, 'slow': slow, 'medium': medium, 'fast': fast, 'max': max_sp}

    def defuzzify(self, pump_rules):
        numerator = (pump_rules['stop']*PUMP_STOP + pump_rules['slow']*PUMP_SLOW +
                     pump_rules['medium']*PUMP_MEDIUM + pump_rules['fast']*PUMP_FAST +
                     pump_rules['max']*PUMP_MAX)
        denominator = sum(pump_rules.values())
        if denominator == 0:
            return 0.0
        return min(numerator / denominator, PUMP_MAX)

    def compute(self, level, rate):
        return self.defuzzify(self.apply_rules(self.fuzzify_level(level), self.fuzzify_rate(rate)))

    def get_debug_info(self, level, rate):
        fl = self.fuzzify_level(level)
        fr = self.fuzzify_rate(rate)
        pr = self.apply_rules(fl, fr)
        ps = self.defuzzify(pr)
        return {'level_fuzzy': fl, 'rate_fuzzy': fr, 'pump_rules': pr, 'pump_speed': ps}


# =============================================================================
# DEO 3: MODEL KOTLA
# =============================================================================

class BoilerModel:
    def __init__(self):
        self.level = 50.0
        self.rate = 0.0
        self.pump_speed = 0.0
        self.consumption = NORMAL_CONSUMPTION
        self.fault_active = False
        self._frame = 0
        self._history = []
        self._pump_history = []
        self._target_history = []

    def update(self, pump_speed, dt=1.0/FPS):
        self._frame += 1
        self.pump_speed = pump_speed
        base = HIGH_CONSUMPTION if self.fault_active else NORMAL_CONSUMPTION
        wave = CONSUMPTION_PATTERN_AMP * math.sin(CONSUMPTION_PATTERN_FREQ * self._frame)
        self.consumption = base + wave
        pump_flow = (pump_speed / 100.0) * PUMP_MAX_FLOW
        delta = (pump_flow - self.consumption - LEAK_RATE) * dt * FPS
        self.rate = delta
        self.level = max(0, min(100, self.level + delta))
        if self._frame % 2 == 0:
            self._history.append(self.level)
            self._pump_history.append(pump_speed)
            self._target_history.append(TARGET_LEVEL)
            if len(self._history) > MAX_HISTORY_POINTS:
                self._history.pop(0)
                self._pump_history.pop(0)
                self._target_history.pop(0)

    def toggle_fault(self):
        self.fault_active = not self.fault_active

    def get_status(self):
        if self.fault_active:
            return "KVAR"
        if self.level < MIN_SAFE_LEVEL or self.level > MAX_SAFE_LEVEL:
            return "KRITIČNO"
        if self.level < 30 or self.level > 70:
            return "UPOZORENJE"
        return "NORMALAN"

    def get_status_color(self):
        s = self.get_status()
        if s == "NORMALAN": return GREEN_OK
        if s == "UPOZORENJE": return WARNING_ORANGE
        if s == "KRITIČNO": return RED
        return DARK_RED


# =============================================================================
# DEO 4: VIZUELIZACIJA
# =============================================================================

def draw_boiler(win, boiler, frame, label_font, small_f):
    """Crta kotao sa nivoom vode."""
    bx, by = 30, 30
    bw = 180
    bh = 200

    # Okvir kotla
    pg.draw.rect(win, METAL_DARK, (bx-3, by-3, bw+6, bh+6))
    pg.draw.rect(win, METAL_LIGHT, (bx, by, bw, bh))
    pg.draw.rect(win, BLACK, (bx, by, bw, bh), 2)

    # Voda
    wh = int((boiler.level / 100.0) * (bh - 4))
    wy = by + bh - 2 - wh
    wc = (255, 100, 100) if boiler.level < MIN_SAFE_LEVEL else ((255, 150, 50) if boiler.level > MAX_SAFE_LEVEL else BLUE)
    if wh > 0:
        pg.draw.rect(win, wc, (bx+2, wy, bw-4, wh))
        for i in range(0, bw-4, 8):
            wvy = wy + int(2 * math.sin((i + frame*2) * 0.1))
            pg.draw.line(win, BLUE_LIGHT, (bx+2+i, wvy), (bx+2+i+4, wvy), 1)

    # Bezbedna zona
    sly = by + bh - int((MIN_SAFE_LEVEL/100) * bh)
    shy = by + bh - int((MAX_SAFE_LEVEL/100) * bh)
    pg.draw.line(win, GREEN_OK, (bx, sly), (bx+bw, sly), 2)
    pg.draw.line(win, GREEN_OK, (bx, shy), (bx+bw, shy), 2)

    # Ciljani nivo
    ty = by + bh - int((TARGET_LEVEL/100) * bh)
    for i in range(0, bw, 10):
        pg.draw.line(win, GOLD, (bx+i, ty), (bx+i+5, ty), 2)

    # Skala
    for pct in [0, 25, 50, 75, 100]:
        y = by + bh - int((pct/100) * bh)
        pg.draw.line(win, BLACK, (bx-8, y), (bx, y), 1)
        lbl = small_f.render(f"{pct}%", True, BLACK)
        win.blit(lbl, (bx-28, y-5))

    # Alarm
    if boiler.get_status() in ["KRITIČNO", "KVAR"] and (frame // ALARM_BLINK_SPEED) % 2 == 0:
        pg.draw.rect(win, RED, (bx, by, bw, bh), 3)

    # Labela
    win.blit(label_font.render("KOTAO", True, WHITE), (bx + bw//2 - 25, by - 18))


def draw_turbine(win, boiler, frame, label_font, small_f):
    """Crta turbinu sa vizuelizacijom potrosnje."""
    tx, ty = 260, 30
    tw = 80
    th = 100

    # Telo turbine
    pg.draw.rect(win, TURBINE_GREY, (tx, ty, tw, th), border_radius=5)
    pg.draw.rect(win, BLACK, (tx, ty, tw, th), 2, border_radius=5)

    # Pokazivac potrosnje (vertikalni stub)
    bar_x = tx + 10
    bar_y = ty + 10
    bar_w = 15
    bar_h = th - 20
    pg.draw.rect(win, (40, 42, 48), (bar_x, bar_y, bar_w, bar_h))

    # Ispunjavanje prema potrosnji
    fill_h = int((boiler.consumption / 3.0) * bar_h)
    fill_y = bar_y + bar_h - fill_h
    fill_color = RED if boiler.consumption > 2.0 else WARNING_ORANGE if boiler.consumption > 1.5 else GREEN_OK
    if fill_h > 0:
        pg.draw.rect(win, fill_color, (bar_x, fill_y, bar_w, fill_h))

    # Vrednost potrosnje
    win.blit(small_f.render(f"{boiler.consumption:.2f}", True, WHITE), (bar_x - 2, bar_y + bar_h + 4))
    win.blit(small_f.render("%/s", True, (150, 150, 150)), (bar_x - 2, bar_y + bar_h + 16))

    # Animacija rotacije
    cx = tx + tw - 25
    cy = ty + th//2
    radius = 18
    pg.draw.circle(win, (100, 105, 110), (cx, cy), radius)
    pg.draw.circle(win, BLACK, (cx, cy), radius, 2)
    for i in range(4):
        angle = frame * 0.15 + i * (math.pi / 2)
        x1 = cx + int(5 * math.cos(angle))
        y1 = cy + int(5 * math.sin(angle))
        x2 = cx + int(radius * 0.8 * math.cos(angle))
        y2 = cy + int(radius * 0.8 * math.sin(angle))
        pg.draw.line(win, (60, 65, 70), (x1, y1), (x2, y2), 3)

    # Para iz turbine
    for i in range(3):
        sx = cx + int(10 * math.sin(frame * 0.1 + i * 2))
        sy = ty - 5 - (frame * 2 + i * 8) % 20
        pg.draw.circle(win, STEAM_LIGHT, (sx, sy), 3)

    # Labela
    win.blit(label_font.render("TURBINA", True, WHITE), (tx + 10, ty - 18))


def draw_pump(win, boiler, frame, label_font, small_f):
    """Crta pumpu sa vizuelizacijom protoka."""
    px, py = 260, 160
    pw = 80
    ph = 70

    # Telo pumpe
    pump_color = PUMP_BLUE if boiler.pump_speed > 0 else BUTTON_COLOR
    pg.draw.rect(win, pump_color, (px, py, pw, ph), border_radius=8)
    pg.draw.rect(win, BLACK, (px, py, pw, ph), 2, border_radius=8)

    # Pokazivac brzine (horizontalni stub)
    bar_x = px + 8
    bar_y = py + 10
    bar_w = pw - 16
    bar_h = 12
    pg.draw.rect(win, (40, 42, 48), (bar_x, bar_y, bar_w, bar_h))

    fill_w = int((boiler.pump_speed / 100.0) * bar_w)
    fill_color = GREEN_OK if boiler.pump_speed < 50 else WARNING_ORANGE if boiler.pump_speed < 80 else RED
    if fill_w > 0:
        pg.draw.rect(win, fill_color, (bar_x, bar_y, fill_w, bar_h))

    # Vrednosti
    win.blit(small_f.render(f"{boiler.pump_speed:.1f}%", True, WHITE), (px + pw//2 - 18, py + 28))

    # Protok
    flow = (boiler.pump_speed / 100.0) * PUMP_MAX_FLOW
    win.blit(small_f.render(f"Protok: {flow:.2f}%/s", True, GOLD), (px + 5, py + 44))

    # Animacija (pulsiranje)
    pulse = int(3 * math.sin(frame * 0.2))
    pg.draw.circle(win, (100, 160, 240), (px + pw//2, py + ph - 10), 6 + pulse)

    # Labela
    win.blit(label_font.render("PUMPA", True, WHITE), (px + 20, py - 18))


def draw_pipes(win):
    """Crta cevi izmedju elemenata."""
    # Kotao -> Turbina (para)
    pg.draw.line(win, PIPE_GREY, (210, 80), (260, 80), 4)
    pg.draw.polygon(win, PIPE_GREY, [(255, 75), (265, 80), (255, 85)])

    # Pumpa -> Kotao (voda)
    pg.draw.line(win, PIPE_GREY, (260, 195), (120, 195), 4)
    pg.draw.line(win, PIPE_GREY, (120, 195), (120, 230), 4)
    pg.draw.polygon(win, PIPE_GREY, [(115, 225), (120, 235), (125, 225)])


def draw_graph(win, boiler, gx, gy, gw, gh):
    """Crta grafik istorije nivoa vode i rada pumpe."""
    pg.draw.rect(win, (18, 20, 26), (gx, gy, gw, gh))
    pg.draw.rect(win, PANEL_LINE, (gx, gy, gw, gh), 1)
    if len(boiler._history) < 2:
        return
    for pct in [0.25, 0.5, 0.75]:
        ly = gy + int(pct * gh)
        pg.draw.line(win, (35, 38, 48), (gx, ly), (gx+gw, ly))
    n = len(boiler._history)
    pts = []
    for i, v in enumerate(boiler._history):
        px = gx + int((i/(n-1))*(gw-4)) + 2
        py = gy + gh - 2 - int((v/100)*(gh-4))
        pts.append((px, py))
    if len(pts) > 1:
        pg.draw.lines(win, BLUE_LIGHT, False, pts, 2)
    pts_t = []
    for i, v in enumerate(boiler._target_history):
        px = gx + int((i/(n-1))*(gw-4)) + 2
        py = gy + gh - 2 - int((v/100)*(gh-4))
        pts_t.append((px, py))
    if len(pts_t) > 1:
        for i in range(len(pts_t)-1):
            if i % 3 == 0:
                pg.draw.line(win, GOLD, pts_t[i], pts_t[i+1], 1)
    pts_p = []
    for i, v in enumerate(boiler._pump_history):
        px = gx + int((i/(n-1))*(gw-4)) + 2
        py = gy + gh - 2 - int((v/100)*(gh-4))
        pts_p.append((px, py))
    if len(pts_p) > 1:
        pg.draw.lines(win, (80, 200, 120), False, pts_p, 1)


def draw_fuzzy_panel(win, font, small_font, fi, px, py, pw):
    """Crta fazi panel sa aktivacijom skupova i pravila."""
    t = font.render("FAZI KONTROLER", True, GOLD)
    win.blit(t, (px, py))

    # Nivo
    gy = py + 16
    GH = 45
    GW = pw - 12
    gx = px + 6
    pg.draw.rect(win, (18, 20, 26), (gx, gy, GW, GH))
    pg.draw.rect(win, PANEL_LINE, (gx, gy, GW, GH), 1)

    colors = {'kritično_nizak': (255,80,80), 'nizak': (255,200,50), 'srednji': (80,220,100),
              'visok': (80,160,255), 'kritično_visok': (255,50,50)}
    for key, col in colors.items():
        pts = []
        for pxx in range(GW):
            lv = (pxx/GW)*100
            if key == 'kritično_nizak':
                v = max(0, 1-lv/(100*LEVEL_CRIT_LOW_END))
            elif key == 'nizak':
                v = max(0, 1-abs(lv/100-LEVEL_LOW_CENTER)/LEVEL_LOW_WIDTH)
            elif key == 'srednji':
                v = max(0, 1-abs(lv/100-LEVEL_MID_CENTER)/LEVEL_MID_WIDTH)
            elif key == 'visok':
                v = max(0, 1-abs(lv/100-LEVEL_HIGH_CENTER)/LEVEL_HIGH_WIDTH)
            else:
                v = max(0, min(1, (lv/100-LEVEL_CRIT_HIGH_START)/(1-LEVEL_CRIT_HIGH_START)))
            pyy = gy + GH - 2 - int(v*(GH-4))
            pts.append((gx+pxx, pyy))
        if len(pts) > 1:
            pg.draw.lines(win, col, False, pts, 2)

    tw = sum(fi['level_fuzzy'].values())
    w = sum(v*{'kritično_nizak':5,'nizak':25,'srednji':50,'visok':75,'kritično_visok':95}[k]
            for k,v in fi['level_fuzzy'].items())/tw if tw else 50
    cx = gx + int((w/100)*GW)
    pg.draw.line(win, WHITE, (cx, gy), (cx, gy+GH), 2)

    # Legenda nivo
    ly = gy + GH + 4
    labs = {'kritično_nizak':'Krit.nizak','nizak':'Nizak','srednji':'Srednji','visok':'Visok','kritično_visok':'Krit.visok'}
    for i, (k, c) in enumerate(colors.items()):
        a = fi['level_fuzzy'][k] >= 0.05
        c2 = c if a else (50,50,55)
        txt = small_font.render(f"{labs[k]}:{fi['level_fuzzy'][k]:.2f}", True, c2)
        rx = gx + (i%2)*(GW//2)
        ry = ly + (i//2)*11
        pg.draw.rect(win, c2, (rx, ry+1, 5, 5))
        win.blit(txt, (rx+7, ry))

    # Brzina
    gy2 = ly + 28
    pg.draw.rect(win, (18, 20, 26), (gx, gy2, GW, GH))
    pg.draw.rect(win, PANEL_LINE, (gx, gy2, GW, GH), 1)
    cols_r = {'brzo_pada':(255,80,80), 'sporo_pada':(255,160,80), 'stabilan':(80,220,100),
              'sporo_raste':(80,160,255), 'brzo_raste':(80,80,255)}
    for key, col in cols_r.items():
        pts = []
        for pxx in range(GW):
            rv = (pxx/GW)*10 - 5
            if key == 'brzo_pada':
                v = max(0, 1-abs(rv-RATE_FAST_DROP_CENTER)/RATE_SET_WIDTH)
            elif key == 'sporo_pada':
                v = max(0, 1-abs(rv-RATE_SLOW_DROP_CENTER)/RATE_SET_WIDTH)
            elif key == 'stabilan':
                v = max(0, 1-abs(rv)/RATE_STABLE_WIDTH)
            elif key == 'sporo_raste':
                v = max(0, 1-abs(rv-RATE_SLOW_RISE_CENTER)/RATE_SET_WIDTH)
            else:
                v = max(0, 1-abs(rv-RATE_FAST_RISE_CENTER)/RATE_SET_WIDTH)
            pyy = gy2 + GH - 2 - int(v*(GH-4))
            pts.append((gx+pxx, pyy))
        if len(pts) > 1:
            pg.draw.lines(win, col, False, pts, 2)

    twr = sum(fi['rate_fuzzy'].values())
    wr = sum(v*{'brzo_pada':-4,'sporo_pada':-1.5,'stabilan':0,'sporo_raste':1.5,'brzo_raste':4}[k]
             for k,v in fi['rate_fuzzy'].items())/twr if twr else 0
    cxr = gx + int(((wr+5)/10)*GW)
    pg.draw.line(win, WHITE, (cxr, gy2), (cxr, gy2+GH), 2)

    # Legenda brzina
    ly2 = gy2 + GH + 4
    for i, (k, c) in enumerate(cols_r.items()):
        a = fi['rate_fuzzy'][k] >= 0.05
        c2 = c if a else (50,50,55)
        txt = small_font.render(f"{k}:{fi['rate_fuzzy'][k]:.2f}", True, c2)
        rx = gx + (i%2)*(GW//2)
        ry = ly2 + (i//2)*11
        pg.draw.rect(win, c2, (rx, ry+1, 5, 5))
        win.blit(txt, (rx+7, ry))

    # Pravila
    ry = ly2 + 30
    t2 = font.render("PRAVILA", True, GOLD)
    win.blit(t2, (gx, ry))
    rules = fi['pump_rules']
    rc = {'stop':(150,150,150), 'slow':(80,200,120), 'medium':(80,160,255),
          'fast':(255,200,50), 'max':(255,80,80)}
    rl = {'stop':'STOP(0%)', 'slow':'SLOW(25%)', 'medium':'MED(55%)',
          'fast':'FAST(80%)', 'max':'MAX(100%)'}
    bh = 10
    for i, (k, c) in enumerate(rc.items()):
        ry2 = ry + 14 + i*(bh+2)
        pg.draw.rect(win, (30,32,38), (gx, ry2, GW, bh))
        aw = int(rules[k]*GW)
        if aw > 0:
            pg.draw.rect(win, c, (gx, ry2, aw, bh))
        txt = small_font.render(f"{rl[k]}:{rules[k]:.2f}", True, WHITE)
        win.blit(txt, (gx+2, ry2))

    # Izlaz
    fy = ry + 14 + 5*(bh+2) + 4
    fs = font.render(f"PUMPA: {fi['pump_speed']:.1f}%", True, GOLD)
    win.blit(fs, (gx, fy))


# =============================================================================
# DEO 5: UI
# =============================================================================

def draw_button(win, rect, label, font, hover, active=False,
                c_normal=BUTTON_COLOR, c_hover=BUTTON_HOVER, c_active=BUTTON_ACTIVE):
    col = c_active if active else (c_hover if hover else c_normal)
    pg.draw.rect(win, col, rect, border_radius=5)
    pg.draw.rect(win, PANEL_LINE, rect, 1, border_radius=5)
    txt = font.render(label, True, WHITE)
    win.blit(txt, txt.get_rect(center=rect.center))


def draw_info(win, font, small_font, boiler, x, y, w):
    rows = [
        ("Nivo", f"{boiler.level:.1f}%", boiler.get_status_color()),
        ("Promena", f"{boiler.rate:.2f}%/s", LIGHT_BLUE),
        ("Potrosnja", f"{boiler.consumption:.2f}%/s", STEAM_GREY),
        ("Protok pumpe", f"{(boiler.pump_speed/100)*PUMP_MAX_FLOW:.2f}%/s", BLUE_LIGHT),
        ("Status", boiler.get_status(), boiler.get_status_color()),
    ]
    h = len(rows)*16 + 6
    bx = pg.Rect(x, y, w, h)
    pg.draw.rect(win, (18,20,28), bx, border_radius=3)
    pg.draw.rect(win, PANEL_LINE, bx, 1, border_radius=3)
    for i, (lbl, val, col) in enumerate(rows):
        iy = bx.y + 3 + i*16
        win.blit(small_font.render(lbl, True, (130,130,150)), (bx.x+4, iy))
        vs = small_font.render(val, True, col)
        win.blit(vs, (bx.right-4-vs.get_width(), iy))


# =============================================================================
# DEO 6: GLAVNA PETLJA
# =============================================================================

def game_loop():
    pg.init()
    win = pg.display.set_mode((TOTAL_WIDTH, HEIGHT))
    pg.display.set_caption("Fazi Kontroler Pumpe v1.0")
    clock = pg.time.Clock()

    global small_font
    font = pg.font.SysFont("consolas", 11, bold=True)
    title_font = pg.font.SysFont("consolas", 14, bold=True)
    small_font = pg.font.SysFont("consolas", 9)

    boiler = BoilerModel()
    fuzzy = FuzzyController()
    frame = 0
    running = True
    sim_active = False
    prev_click = False

    PX = WIDTH + 6
    PW = SIDE_PANEL_WIDTH - 12

    while running:
        clock.tick(FPS)
        mouse = pg.mouse.get_pos()
        click = pg.mouse.get_pressed()[0]
        ct = click and not prev_click
        prev_click = click

        for e in pg.event.get():
            if e.type == pg.QUIT:
                pg.quit()
                exit()

        win.fill(DARK_GREY)
        pg.draw.rect(win, (40,42,48), (0, 0, WIDTH, HEIGHT))

        for i in range(HEIGHT):
            a = i/HEIGHT
            pg.draw.line(win, (int(25+a*10), int(25+a*10), int(30+a*15)), (WIDTH, i), (TOTAL_WIDTH, i))

        t = title_font.render("FAZI KONTROLER", True, GOLD)
        win.blit(t, (WIDTH+(SIDE_PANEL_WIDTH-t.get_width())//2, 3))
        pg.draw.line(win, PANEL_LINE, (WIDTH+4, 18), (TOTAL_WIDTH-4, 18), 1)

        x0 = WIDTH + 6
        bw = SIDE_PANEL_WIDTH - 12

        if not sim_active:
            sb = pg.Rect(x0, 22, bw, 22)
            draw_button(win, sb, "START", font, sb.collidepoint(mouse), c_normal=BTN_GREEN, c_hover=BTN_GREEN_H)
            if sb.collidepoint(mouse) and ct:
                sim_active = True
                frame = 0
        else:
            st = "KVAR!" if boiler.fault_active else "OK"
            sc = WARNING_ORANGE if boiler.fault_active else GREEN_OK
            win.blit(font.render(st, True, sc), (x0, 26))

        if sim_active:
            fb = pg.Rect(x0, 46, bw, 20)
            draw_button(win, fb, f"KVAR:{'ON' if boiler.fault_active else 'OFF'}",
                       small_font, fb.collidepoint(mouse), active=boiler.fault_active,
                       c_normal=BTN_RED, c_hover=BTN_RED_H, c_active=DARK_RED)
            if fb.collidepoint(mouse) and ct:
                boiler.toggle_fault()

        rb = pg.Rect(x0, 68, bw, 20)
        draw_button(win, rb, "RESET", font, rb.collidepoint(mouse))
        if rb.collidepoint(mouse) and ct:
            boiler = BoilerModel()
            frame = 0
            sim_active = False

        eb = pg.Rect(x0, HEIGHT-26, bw, 22)
        draw_button(win, eb, "IZLAZ", font, eb.collidepoint(mouse), c_normal=BTN_RED, c_hover=BTN_RED_H)
        if eb.collidepoint(mouse) and ct:
            return

        if sim_active:
            fi = fuzzy.get_debug_info(boiler.level, boiler.rate)
            ps = fuzzy.compute(boiler.level, boiler.rate)
            boiler.update(ps)
            frame += 1

            draw_boiler(win, boiler, frame, font, small_font)
            draw_turbine(win, boiler, frame, font, small_font)
            draw_pump(win, boiler, frame, font, small_font)
            draw_pipes(win)
            draw_graph(win, boiler, 30, HEIGHT-85, WIDTH-60, 70)
            draw_info(win, font, small_font, boiler, x0, 92, bw)
            draw_fuzzy_panel(win, font, small_font, fi, PX, 170, PW)
        else:
            lines = ["UPUTSTVO:", "", "1. START - pokreni", "2. KVAR - simuliraj",
                    "   naglu potrosnju", "", "Bezbedna: 20-80%", "Cilj: 50%"]
            for i, line in enumerate(lines):
                col = GOLD if i == 0 else (180,180,200)
                s = small_font.render(line, True, col)
                win.blit(s, (WIDTH//2-s.get_width()//2, 100+i*13))

        pg.display.flip()


# =============================================================================
# DEO 7: MENI
# =============================================================================

def main_menu():
    pg.init()
    screen = pg.display.set_mode((360, 260))
    pg.display.set_caption("Fazi Kontroler Pumpe v1.0")
    clock = pg.time.Clock()
    font = pg.font.SysFont("consolas", 12, bold=True)
    tf = pg.font.SysFont("consolas", 18, bold=True)
    sf = pg.font.SysFont("consolas", 10)

    running = True
    while running:
        clock.tick(60)
        mouse = pg.mouse.get_pos()
        click = pg.mouse.get_pressed()[0]

        for i in range(260):
            a = i/260
            pg.draw.line(screen, (int(18+a*12), int(18+a*12), int(22+a*18)), (0, i), (360, i))

        t = tf.render("FAZI KONTROLER", True, GOLD)
        screen.blit(t, ((360-t.get_width())//2, 15))
        screen.blit(sf.render("Regulacija pumpe u parnom kotlu", True, (180,180,200)),
                   ((360-sf.render("Regulacija pumpe u parnom kotlu", True, (180,180,200)).get_width())//2, 42))

        lines = ["[U1] Nivo vode (0-100%)", "[U2] Brzina promene (%/s)",
                "[I]  Brzina pumpe (0-100%)", "", "[F]  5+5 fazi skupova",
                "[P]  15 IF-THEN pravila", "[D]  Centroid metoda"]
        for i, line in enumerate(lines):
            col = GOLD if line.startswith("[") else (200,210,200)
            s = sf.render(line, True, col)
            screen.blit(s, (25, 65+i*12))

        btn = pg.Rect(80, 200, 200, 36)
        hov = btn.collidepoint(mouse)
        pg.draw.rect(screen, BTN_GREEN_H if hov else BTN_GREEN, btn, border_radius=6)
        pg.draw.rect(screen, (80,180,90), btn, 1, border_radius=6)
        screen.blit(font.render("POKRENI", True, WHITE),
                   font.render("POKRENI", True, WHITE).get_rect(center=btn.center))
        if hov and click:
            game_loop()
            return

        for e in pg.event.get():
            if e.type == pg.QUIT:
                running = False
        pg.display.flip()
    pg.quit()


if __name__ == "__main__":
    main_menu()
