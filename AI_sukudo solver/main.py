import sys
import os
import threading
import copy
import time
import random
import pygame
import pygame.gfxdraw
import io
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'modules'))
from puzzle_generator import generate_puzzle
from algorithms import (solve_backtracking, solve_ac3_mrv,
                         solve_forward_checking, solve_simulated_annealing)
from performance import PerformanceTracker, ALGO_COLORS, DIFFICULTIES

W, H = 1100, 720
FPS  = 60

C = {
    'bg':         (14,  17,  35),
    'panel':      (22,  33,  62),
    'accent':     (80, 200, 240),
    'accent2':    (240, 100, 60),
    'gold':       (255, 200,  50),
    'text':       (220, 230, 255),
    'text_dim':   (120, 130, 160),
    'cell_bg':    (30,  40,  70),
    'cell_fixed': (20,  28,  55),
    'cell_sel':   (40,  80, 140),
    'grid_line':  (50,  65, 110),
    'grid_bold':  (100,140, 220),
    'btn':        (40,  60, 110),
    'btn_hover':  (60,  90, 160),
    'btn_active': (80, 200, 240),
    'green':      ( 50, 220, 120),
    'red':        (220,  70,  70),
    'yellow':     (240, 190,  60),
    'orange':     (240, 140,  40),
    'algo_bt':    (231,  76,  60),
    'algo_ac3':   ( 46, 204, 113),
    'algo_fc':    ( 52,152, 219),
    'algo_sa':    (243,156,  18),
}

ALGO_NAMES  = ['Backtracking', 'AC-3 + MRV', 'Forward Checking', 'Simulated Annealing']
ALGO_COLORS_RGB = {
    'Backtracking':        C['algo_bt'],
    'AC-3 + MRV':          C['algo_ac3'],
    'Forward Checking':    C['algo_fc'],
    'Simulated Annealing': C['algo_sa'],
}
ALGO_FUNCS = {
    'Backtracking':        solve_backtracking,
    'AC-3 + MRV':          solve_ac3_mrv,
    'Forward Checking':    solve_forward_checking,
    'Simulated Annealing': solve_simulated_annealing,
}

def load_font(size, bold=False):
    try:
        if bold:
            return pygame.font.SysFont('dejavusans', size, bold=True)
        return pygame.font.SysFont('dejavusans', size)
    except Exception:
        return pygame.font.SysFont(None, size)

def draw_rounded_rect(surf, color, rect, radius=12, border=0, border_color=None):
    pygame.draw.rect(surf, color, rect, border_radius=radius)
    if border and border_color:
        pygame.draw.rect(surf, border_color, rect, border, border_radius=radius)

def draw_text(surf, text, font, color, x, y, anchor='topleft'):
    s = font.render(text, True, color)
    r = s.get_rect()
    setattr(r, anchor, (x, y))
    surf.blit(s, r)
    return r


class Button:
    def __init__(self, rect, text, font, color=None, hover_color=None,
                 text_color=None, radius=10, active=False):
        self.rect        = pygame.Rect(rect)
        self.text        = text
        self.font        = font
        self.color       = color or C['btn']
        self.hover_color = hover_color or C['btn_hover']
        self.text_color  = text_color or C['text']
        self.radius      = radius
        self.active      = active
        self._hovered    = False

    def draw(self, surf):
        col = C['btn_active'] if self.active else (self.hover_color if self._hovered else self.color)
        draw_rounded_rect(surf, col, self.rect, self.radius)
        draw_text(surf, self.text, self.font, self.text_color,
                  self.rect.centerx, self.rect.centery, 'center')

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self._hovered = self.rect.collidepoint(event.pos)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                return True
        return False


class SudokuGrid:
    def __init__(self, x, y, cell_size=52):
        self.x = x
        self.y = y
        self.cs = cell_size
        self.size = cell_size * 9
        self.puzzle       = None
        self.grid         = None
        self.solution     = None
        self.steps        = []
        self.step_idx     = 0
        self.animating    = False
        self.anim_speed   = 3
        self.changed_cells = set()

    def load(self, puzzle, solution=None, steps=None):
        self.puzzle        = [row[:] for row in puzzle]
        self.grid          = [row[:] for row in puzzle]
        self.solution      = solution
        self.steps         = steps or []
        self.step_idx      = 0
        self.animating     = False
        self.changed_cells = set()

    def animate(self):
        self.animating  = True
        self.step_idx   = 0
        self.grid       = [row[:] for row in self.puzzle]

    def update(self):
        if self.animating and self.steps:
            for _ in range(self.anim_speed):
                if self.step_idx < len(self.steps):
                    prev      = self.grid
                    self.grid = [row[:] for row in self.steps[self.step_idx]]
                    self.changed_cells = set()
                    for r in range(9):
                        for c in range(9):
                            if prev[r][c] != self.grid[r][c]:
                                self.changed_cells.add((r, c))
                    self.step_idx += 1
                else:
                    self.animating     = False
                    self.changed_cells = set()
                    break

    def draw(self, surf, fonts):
        if self.grid is None:
            return
        x, y, cs  = self.x, self.y, self.cs
        fixed_set  = {(r, c) for r in range(9) for c in range(9)
                      if self.puzzle and self.puzzle[r][c] != 0}
        for r in range(9):
            for c in range(9):
                cx  = x + c * cs
                cy  = y + r * cs
                val = self.grid[r][c]
                if (r, c) in self.changed_cells:
                    bg = C['cell_sel']
                elif (r, c) in fixed_set:
                    bg = C['cell_fixed']
                else:
                    bg = C['cell_bg']
                pygame.draw.rect(surf, bg, (cx, cy, cs-1, cs-1), border_radius=4)
                if val != 0:
                    col = C['accent'] if (r, c) in fixed_set else C['text']
                    if (r, c) in self.changed_cells:
                        col = C['gold']
                    draw_text(surf, str(val), fonts['num'],
                              col, cx + cs//2, cy + cs//2, 'center')
        for i in range(10):
            lw  = 3 if i % 3 == 0 else 1
            col = C['grid_bold'] if i % 3 == 0 else C['grid_line']
            pygame.draw.line(surf, col, (x, y + i*cs), (x + 9*cs, y + i*cs), lw)
            pygame.draw.line(surf, col, (x + i*cs, y), (x + i*cs, y + 9*cs), lw)

    def is_solved(self):
        if self.grid is None:
            return False
        for row in self.grid:
            if 0 in row:
                return False
        return True


class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption('AI Sudoku Solver & Evaluator')
        self.screen = pygame.display.set_mode((W, H))
        self.clock  = pygame.time.Clock()

        self.fonts = {
            'title':   load_font(36, bold=True),
            'heading': load_font(22, bold=True),
            'body':    load_font(16),
            'small':   load_font(13),
            'num':     load_font(26, bold=True),
            'badge':   load_font(14, bold=True),
            'btn':     load_font(15, bold=True),
            'mono':    load_font(14),
        }

        self.screen_id  = 'home'
        self.tracker    = PerformanceTracker()
        self.diff       = 'Medium'
        self.algo_name  = 'AC-3 + MRV'
        self.puzzle     = None
        self.solution   = None
        self.result     = None
        self.solving    = False
        self.solve_thread = None
        self.grid_widget  = SudokuGrid(40, 80, cell_size=54)

        self.dash_metric    = 'time'
        self.chart_surf     = None
        self.chart_loading  = False
        # horizontal scroll for chart
        self.chart_scroll_x = 0
        # chart rendered to fit the panel exactly — no scrolling needed
        self.CHART_RENDER_W = 720
        self.CHART_RENDER_H = 300

        # vertical scroll for results table
        self.table_scroll   = 0
        self.TABLE_ROW_H    = 20

        # Dashboard layout — table on LEFT, chart on RIGHT (two-column)
        self.TABLE_AREA_X   = 14
        self.TABLE_AREA_Y   = 100
        self.TABLE_AREA_W   = 310
        self.TABLE_AREA_H   = H - 108

        self.CHART_AREA_X   = self.TABLE_AREA_X + self.TABLE_AREA_W + 10
        self.CHART_AREA_Y   = 100
        self.CHART_AREA_W   = W - self.CHART_AREA_X - 14
        self.CHART_AREA_H   = H - 108

        self.adv_puzzle   = None
        self.adv_solution = None
        self.adv_results  = {}
        self.adv_grids    = {}
        self.adv_running  = False
        self.adv_done     = False

        self._build_ui()
        self._new_puzzle()

    def _build_ui(self):
        f  = self.fonts
        px = 560

        self.home_btns = {
            'solve': Button((W//2-180, 280, 160, 48), 'Solve Mode',  f['btn']),
            'dash':  Button((W//2+20,  280, 160, 48), 'Dashboard',   f['btn']),
            'adv':   Button((W//2-80,  360, 160, 48), 'Adversarial', f['btn'], color=C['algo_sa']),
        }

        self.diff_btns = {}
        for i, d in enumerate(['Easy','Medium','Hard','Expert']):
            self.diff_btns[d] = Button(
                (px + i*100, 90, 90, 32), d, f['small'], active=(d == self.diff))

        self.algo_btns = {}
        short = {'Backtracking':'Backtrack','AC-3 + MRV':'AC-3+MRV',
                 'Forward Checking':'Fwd Check','Simulated Annealing':'Sim. Anneal'}
        for i, a in enumerate(ALGO_NAMES):
            self.algo_btns[a] = Button(
                (px + (i%2)*133, 148+(i//2)*38, 123, 30),
                short[a], f['small'], color=ALGO_COLORS_RGB[a], active=(a == self.algo_name))

        self.solve_btn   = Button((px,     230, 200, 44), 'SOLVE',       f['btn'], color=C['green'])
        self.new_btn     = Button((px+210, 230, 120, 44), 'New Puzzle',  f['btn'])
        self.anim_btn    = Button((px,     284, 120, 36), 'Animate',     f['btn'])
        self.skip_btn    = Button((px+130, 284, 90,  36), 'Skip',        f['btn'])
        self.home_btn    = Button((px,     644, 100, 34), '← Home',      f['small'])
        self.to_dash_btn = Button((px+110, 644, 130, 34), 'Dashboard →', f['small'])

        self.metric_btns = {
            'time':       Button((40,  64, 130, 32), 'Time (s)',      f['small'], active=True),
            'states':     Button((180, 64, 130, 32), 'States',        f['small']),
            'backtracks': Button((320, 64, 130, 32), 'Backtracks',    f['small']),
        }
        self.run_all_btn   = Button((W-260, 64, 150, 32), 'Run All Tests', f['small'], color=C['green'])
        self.dash_home_btn = Button((W-100, 64, 90,  32), '← Home',       f['small'])

        self.adv_start_btn = Button((W//2-70, H-60, 140, 38), 'Start Race', f['btn'], color=C['green'])
        self.adv_home_btn  = Button((20,      H-60,  90, 38), '← Home',    f['small'])
        self.adv_new_btn   = Button((120,     H-60, 110, 38), 'New Puzzle', f['small'])

    def _new_puzzle(self):
        self.result  = None
        self.solving = False
        self.puzzle, self.solution = generate_puzzle(self.diff)
        self.grid_widget.load(self.puzzle, self.solution)

    def _run_solver(self, puzzle, algo_name, callback=None):
        func   = ALGO_FUNCS[algo_name]
        result = func([row[:] for row in puzzle])
        if callback:
            callback(result)
        return result

    def _start_solve(self):
        if self.solving:
            return
        self.solving = True
        self.result  = None
        puzzle_copy  = [row[:] for row in self.puzzle]
        algo         = self.algo_name

        def run():
            r = self._run_solver(puzzle_copy, algo)
            self.result  = r
            self.solving = False
            self.grid_widget.load(self.puzzle, self.solution, r['steps'])
            self.grid_widget.grid = [row[:] for row in r['grid']]
            self.tracker.record(self.diff, r)

        self.solve_thread = threading.Thread(target=run, daemon=True)
        self.solve_thread.start()

    def _regen_chart(self):
        self.chart_loading  = True
        self.chart_scroll_x = 0
        metric = self.dash_metric
        # Render at exactly the panel size minus padding so it fills with no scroll
        render_w = self.CHART_AREA_W - 8
        render_h = self.CHART_AREA_H - 16

        def run():
            png = self.tracker.render_comparison_chart(metric, render_w, render_h)
            buf = io.BytesIO(png)
            self.chart_surf    = pygame.image.load(buf, 'chart.png').convert()
            self.chart_loading = False

        threading.Thread(target=run, daemon=True).start()

    def _run_all_tests(self):
        def run():
            for diff in DIFFICULTIES:
                puzzle, _ = generate_puzzle(diff)
                for algo in ALGO_NAMES:
                    r = self._run_solver(puzzle, algo)
                    self.tracker.record(diff, r)
            self._regen_chart()

        threading.Thread(target=run, daemon=True).start()

    def _adv_new_puzzle(self):
        self.adv_puzzle, self.adv_solution = generate_puzzle('Medium')
        self.adv_results = {}
        self.adv_grids   = {}
        self.adv_done    = False

    def _adv_start(self):
        if self.adv_running or not self.adv_puzzle:
            return
        self.adv_running = True
        self.adv_results = {}
        self.adv_done    = False
        agents = ['AC-3 + MRV', 'Simulated Annealing']

        def run_agent(algo):
            r = self._run_solver(self.adv_puzzle, algo)
            self.adv_results[algo] = r
            if len(self.adv_results) == len(agents):
                self.adv_running = False
                self.adv_done    = True

        for a in agents:
            threading.Thread(target=run_agent, args=(a,), daemon=True).start()

    def _table_rows(self):
        rows = []
        for diff in DIFFICULTIES:
            for algo, data in self.tracker.results[diff].items():
                rows.append((diff, algo,
                             f"{data['time']:.4f}",
                             str(data['states']),
                             str(data['backtracks']),
                             '✓' if data['solved'] else '✗'))
        return rows

    def _table_visible(self):
        return max(1, (self.TABLE_AREA_H - 50) // self.TABLE_ROW_H)

    def _chart_scroll_max(self):
        if self.chart_surf is None:
            return 0
        chart_h = self.chart_surf.get_height()
        chart_w = self.chart_surf.get_width()
        scale   = (self.CHART_AREA_H - 16) / max(1, chart_h)
        disp_w  = int(chart_w * scale)
        return max(0, disp_w - self.CHART_AREA_W)
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.screen_id = 'home'

            if self.screen_id == 'home':
                if self.home_btns['solve'].handle_event(event):
                    self.screen_id = 'solve'
                if self.home_btns['dash'].handle_event(event):
                    self.screen_id = 'dashboard'
                    self._regen_chart()
                if self.home_btns['adv'].handle_event(event):
                    self.screen_id = 'adversarial'
                    self._adv_new_puzzle()

            elif self.screen_id == 'solve':
                for d, btn in self.diff_btns.items():
                    if btn.handle_event(event):
                        self.diff = d
                        for b in self.diff_btns.values(): b.active = False
                        btn.active = True
                        self._new_puzzle()
                for a, btn in self.algo_btns.items():
                    if btn.handle_event(event):
                        self.algo_name = a
                        for b in self.algo_btns.values(): b.active = False
                        btn.active = True
                if self.solve_btn.handle_event(event):   self._start_solve()
                if self.new_btn.handle_event(event):     self._new_puzzle()
                if self.anim_btn.handle_event(event) and self.result:
                    self.grid_widget.animate()
                if self.skip_btn.handle_event(event):
                    self.grid_widget.animating = False
                    if self.result:
                        self.grid_widget.grid = [row[:] for row in self.result['grid']]
                if self.home_btn.handle_event(event):    self.screen_id = 'home'
                if self.to_dash_btn.handle_event(event):
                    self.screen_id = 'dashboard'
                    self._regen_chart()

            elif self.screen_id == 'dashboard':
                for m, btn in self.metric_btns.items():
                    if btn.handle_event(event):
                        self.dash_metric = m
                        for b in self.metric_btns.values(): b.active = False
                        btn.active = True
                        self._regen_chart()
                if self.run_all_btn.handle_event(event):   self._run_all_tests()
                if self.dash_home_btn.handle_event(event): self.screen_id = 'home'

                # mouse-wheel: chart area → horizontal scroll, table area → vertical scroll
                if event.type == pygame.MOUSEWHEEL:
                    mx, my = pygame.mouse.get_pos()
                    chart_rect = pygame.Rect(self.CHART_AREA_X, self.CHART_AREA_Y,
                                            self.CHART_AREA_W, self.CHART_AREA_H)
                    table_rect = pygame.Rect(self.TABLE_AREA_X, self.TABLE_AREA_Y,
                                            self.TABLE_AREA_W, self.TABLE_AREA_H)
                    if chart_rect.collidepoint(mx, my):
                        self.chart_scroll_x = max(
                            0, min(self._chart_scroll_max(),
                                   self.chart_scroll_x - event.x * 30 + event.y * 30))
                    elif table_rect.collidepoint(mx, my):
                        rows   = self._table_rows()
                        maxsc  = max(0, len(rows) - self._table_visible())
                        self.table_scroll = max(0, min(maxsc,
                                                       self.table_scroll - event.y))

                # left/right arrow keys for chart scroll
                if event.type == pygame.KEYDOWN and self.screen_id == 'dashboard':
                    if event.key == pygame.K_LEFT:
                        self.chart_scroll_x = max(0, self.chart_scroll_x - 60)
                    if event.key == pygame.K_RIGHT:
                        self.chart_scroll_x = min(self._chart_scroll_max(),
                                                  self.chart_scroll_x + 60)

            elif self.screen_id == 'adversarial':
                if self.adv_start_btn.handle_event(event): self._adv_start()
                if self.adv_home_btn.handle_event(event):  self.screen_id = 'home'
                if self.adv_new_btn.handle_event(event):   self._adv_new_puzzle()

    def draw(self):
        self.screen.fill(C['bg'])
        if   self.screen_id == 'home':        self._draw_home()
        elif self.screen_id == 'solve':       self._draw_solve()
        elif self.screen_id == 'dashboard':   self._draw_dashboard()
        elif self.screen_id == 'adversarial': self._draw_adversarial()
        pygame.display.flip()

    def _draw_home(self):
        s = self.screen
        f = self.fonts
        for i in range(0, W, 60):
            pygame.draw.line(s, (25,30,55), (i,0), (i,H), 1)
        for i in range(0, H, 60):
            pygame.draw.line(s, (25,30,55), (0,i), (W,i), 1)
        draw_text(s, 'AI SUDOKU SOLVER', f['title'], C['accent'],  W//2, 120, 'center')
        draw_text(s, '& EVALUATOR',      f['title'], C['accent2'], W//2, 162, 'center')
        draw_text(s, 'CSC202 Artificial Intelligence  ·  UET Lahore',
                  f['body'], C['text_dim'], W//2, 210, 'center')
        badges = [
            ('Backtracking',        C['algo_bt'],  '⊗ Uninformed'),
            ('AC-3 + MRV',          C['algo_ac3'], '◈ Informed'),
            ('Forward Checking',    C['algo_fc'],  '⊕ Propagation'),
            ('Simulated Annealing', C['algo_sa'],  '∿ Local Search'),
        ]
        bx = W//2 - 380
        for i, (name, col, label) in enumerate(badges):
            rx = bx + i * 192
            draw_rounded_rect(s, col + (80,), (rx, 234, 180, 34), radius=8)
            draw_text(s, label, f['small'], (255,255,255), rx+90, 251, 'center')
        for btn in self.home_btns.values():
            btn.draw(s)
        draw_text(s, 'Press ESC at any time to return Home',
                  f['small'], C['text_dim'], W//2, H-30, 'center')

    def _draw_solve(self):
        s = self.screen
        f = self.fonts
        draw_rounded_rect(s, C['panel'], (20, 60, 514, 514+30), radius=14)
        self.grid_widget.update()
        self.grid_widget.draw(s, f)
        px = 556
        draw_rounded_rect(s, C['panel'], (px-10, 60, W-px, H-80), radius=14)
        draw_text(s, 'DIFFICULTY', f['badge'], C['text_dim'], px, 76)
        for btn in self.diff_btns.values(): btn.draw(s)
        draw_text(s, 'ALGORITHM',  f['badge'], C['text_dim'], px, 135)
        for btn in self.algo_btns.values(): btn.draw(s)
        self.solve_btn.draw(s)
        self.new_btn.draw(s)
        self.anim_btn.draw(s)
        self.skip_btn.draw(s)
        sy = 336
        if self.solving:
            draw_rounded_rect(s, (40, 80, 50), (px, sy, 320, 34), radius=8)
            draw_text(s, 'Solving…', f['body'], C['yellow'], px+10, sy+9)
        elif self.result:
            r      = self.result
            ok_col = C['green'] if r['solved'] else C['red']
            draw_rounded_rect(s, (30, 60, 40), (px, sy, 320, 34), radius=8)
            draw_text(s, '✓ Solved!' if r['solved'] else '✗ No solution',
                      f['body'], ok_col, px+10, sy+9)
            metrics = [('Algorithm', r['name']),
                       ('Time',      f"{r['time']:.4f} s"),
                       ('States',    str(r['states'])),
                       ('Backtracks',str(r['backtracks']))]
            if 'violations' in r:
                metrics.append(('Violations', str(r['violations'])))
            my = sy + 48
            for label, val in metrics:
                draw_rounded_rect(s, C['cell_fixed'], (px, my, 320, 28), radius=6)
                draw_text(s, label, f['small'], C['text_dim'], px+8, my+7)
                col = ALGO_COLORS_RGB.get(r['name'], C['text'])
                draw_text(s, val, f['small'], col, px+315, my+7, 'topright')
                my += 34
        if self.grid_widget.animating and self.grid_widget.steps:
            pct = self.grid_widget.step_idx / len(self.grid_widget.steps)
            pygame.draw.rect(s, C['grid_line'], (px, H-120, 320, 8), border_radius=4)
            pygame.draw.rect(s, C['accent'],    (px, H-120, int(320*pct), 8), border_radius=4)
        self.home_btn.draw(s)
        self.to_dash_btn.draw(s)
        draw_text(s, f'Sudoku — {self.diff}', f['heading'], C['text'], 40, 28, 'topleft')
        draw_text(s, self.algo_name, f['heading'],
                  ALGO_COLORS_RGB.get(self.algo_name, C['accent']), W-20, 28, 'topright')

    def _draw_dashboard(self):
        s = self.screen
        f = self.fonts
        draw_text(s, 'PERFORMANCE DASHBOARD', f['heading'], C['accent'], 20, 18)
        for btn in self.metric_btns.values(): btn.draw(s)
        self.run_all_btn.draw(s)
        self.dash_home_btn.draw(s)

        tx  = self.TABLE_AREA_X
        ty  = self.TABLE_AREA_Y
        tw  = self.TABLE_AREA_W
        th  = self.TABLE_AREA_H
        ax  = self.CHART_AREA_X
        ay  = self.CHART_AREA_Y
        aw  = self.CHART_AREA_W
        ah  = self.CHART_AREA_H

        draw_rounded_rect(s, C['panel'], (tx, ty, tw, th), radius=10)
        draw_text(s, 'RESULTS', f['badge'], C['accent'], tx + 10, ty + 8)

        headers  = ['Diff', 'Algorithm', 'Time', 'States', 'BT']
        col_w    = [42, 108, 52, 52, 36, 22]
        hx, hy   = tx + 8, ty + 28
        for i, h in enumerate(headers):
            draw_text(s, h, f['small'], C['text_dim'], hx, hy)
            hx += col_w[i]
        pygame.draw.line(s, C['grid_bold'], (tx + 4, ty + 44), (tx + tw - 4, ty + 44), 1)

        rows     = self._table_rows()
        has_data = len(rows) > 0

        if not has_data:
            draw_text(s, 'No data yet.', f['small'], C['text_dim'], tx + tw // 2, ty + 70, 'center')
            draw_text(s, 'Click "Run All Tests"', f['small'], C['text_dim'], tx + tw // 2, ty + 88, 'center')
        else:
            row_area = pygame.Rect(tx + 2, ty + 46, tw - 16, th - 50)
            old_clip = s.get_clip()
            s.set_clip(row_area)
            vis = (th - 50) // self.TABLE_ROW_H
            ry  = ty + 48
            for row in rows[self.table_scroll: self.table_scroll + vis]:
                diff, algo, time_s, states, bt, ok = row
                rx = tx + 8
                # zebra stripe
                draw_rounded_rect(s, C['cell_fixed'], (tx + 3, ry - 2, tw - 18, self.TABLE_ROW_H - 1), radius=3)
                for i, cell in enumerate([diff, algo, time_s, states, bt, ok]):
                    col = (ALGO_COLORS_RGB.get(algo, C['text']) if i == 1
                           else C['green'] if cell == '✓'
                           else C['red']   if cell == '✗'
                           else C['text'])
                    draw_text(s, cell, f['small'], col, rx, ry)
                    rx += col_w[i]
                ry += self.TABLE_ROW_H
            s.set_clip(old_clip)

            # Vertical scrollbar
            total = len(rows)
            if total > vis:
                sb_h    = th - 52
                sb_x    = tx + tw - 9
                thumb_h = max(20, int(sb_h * vis / total))
                thumb_y = ty + 48 + int((sb_h - thumb_h) * self.table_scroll
                                        / max(1, total - vis))
                pygame.draw.rect(s, C['grid_line'], (sb_x, ty + 48, 5, sb_h), border_radius=3)
                pygame.draw.rect(s, C['accent'],    (sb_x, thumb_y, 5, thumb_h), border_radius=3)
            draw_text(s, '↕ scroll', f['small'], C['text_dim'], tx + tw - 4, ty + 8, 'topright')

        draw_rounded_rect(s, C['panel'], (ax, ay, aw, ah), radius=10)

        if self.chart_loading:
            draw_text(s, 'Generating chart…', f['body'], C['text_dim'],
                      ax + aw // 2, ay + ah // 2, 'center')
        elif self.chart_surf:
            # Chart was rendered at (aw-8) x (ah-16) — blit directly, no scaling
            s.blit(self.chart_surf, (ax + 4, ay + 8))
        else:
            draw_text(s, 'Solve puzzles or click',      f['body'], C['text_dim'], ax + aw // 2, ay + ah // 2 - 12, 'center')
            draw_text(s, '"Run All Tests" for chart.',  f['body'], C['text_dim'], ax + aw // 2, ay + ah // 2 + 10, 'center')

    def _draw_adversarial(self):
        s = self.screen
        f = self.fonts
        draw_text(s, 'ADVERSARIAL MODE — Agent Race', f['heading'], C['gold'], W//2, 18, 'midtop')
        draw_text(s, 'Two AI agents race to solve the same puzzle. Fastest and most efficient wins.',
                  f['small'], C['text_dim'], W//2, 48, 'midtop')
        self.adv_start_btn.draw(s)
        self.adv_home_btn.draw(s)
        self.adv_new_btn.draw(s)
        if not self.adv_puzzle:
            draw_text(s, 'Press "New Puzzle" to load a puzzle.',
                      f['body'], C['text_dim'], W//2, H//2, 'center')
            return
        agents  = ['AC-3 + MRV', 'Simulated Annealing']
        panel_w = 480
        padding = (W - panel_w * 2 - 40) // 2
        for idx, algo in enumerate(agents):
            px  = padding + idx * (panel_w + 40)
            py  = 74
            col = ALGO_COLORS_RGB[algo]
            draw_rounded_rect(s, col + (60,), (px, py, panel_w, 36), radius=8)
            draw_text(s, algo, f['heading'], (255,255,255), px+panel_w//2, py+18, 'center')
            py += 44
            cs  = 38
            gx  = px + (panel_w - cs*9)//2
            gy  = py
            puzzle    = self.adv_puzzle
            result    = self.adv_results.get(algo)
            grid      = result['grid'] if result else puzzle
            fixed_set = {(r,c) for r in range(9) for c in range(9) if puzzle[r][c] != 0}
            for r in range(9):
                for c in range(9):
                    cx = gx + c*cs; cy = gy + r*cs
                    bg = C['cell_fixed'] if (r,c) in fixed_set else C['cell_bg']
                    pygame.draw.rect(s, bg, (cx,cy,cs-1,cs-1), border_radius=3)
                    v = grid[r][c]
                    if v != 0:
                        tc = C['accent'] if (r,c) in fixed_set else C['text']
                        draw_text(s, str(v), f['body'], tc, cx+cs//2, cy+cs//2, 'center')
            for i in range(10):
                lw = 2 if i%3==0 else 1
                lc = C['grid_bold'] if i%3==0 else C['grid_line']
                pygame.draw.line(s, lc, (gx,gy+i*cs),(gx+9*cs,gy+i*cs), lw)
                pygame.draw.line(s, lc, (gx+i*cs,gy),(gx+i*cs,gy+9*cs), lw)
            sy = gy + 9*cs + 12
            if result:
                ok         = result['solved']
                status_col = C['green'] if ok else C['red']
                draw_text(s, 'SOLVED' if ok else '✗ NOT SOLVED', f['badge'],
                          status_col, px+panel_w//2, sy, 'midtop')
                sy += 26
                for label, val in [('Time',       f"{result['time']:.4f}s"),
                                    ('States',     str(result['states'])),
                                    ('Backtracks', str(result['backtracks']))]:
                    draw_text(s, f'{label}: ', f['small'], C['text_dim'], px+20, sy)
                    draw_text(s, val,           f['small'], col,           px+120, sy)
                    sy += 20
            elif self.adv_running:
                draw_text(s, 'Running…', f['body'], C['yellow'],
                          px+panel_w//2, py+180, 'center')
        if self.adv_done and len(self.adv_results) == 2:
            times  = {a: self.adv_results[a]['time'] for a in agents}
            winner = min(times, key=times.get)
            wr     = pygame.Rect(W//2-200, H-110, 400, 44)
            draw_rounded_rect(s, ALGO_COLORS_RGB[winner], wr, radius=10)
            draw_text(s, f'Winner: {winner}', f['heading'],
                      (255,255,255), W//2, H-88, 'center')

    def run(self):
        while True:
            self.handle_events()
            self.draw()
            self.clock.tick(FPS)

if __name__ == '__main__':
    App().run()