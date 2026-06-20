import os
import io
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

ALGO_COLORS = {
    'Backtracking':       '#E74C3C',
    'AC-3 + MRV':         '#2ECC71',
    'Forward Checking':   '#3498DB',
    'Simulated Annealing':'#F39C12',
}

DIFFICULTIES = ['Easy', 'Medium', 'Hard', 'Expert']
METRICS = ['time', 'states', 'backtracks']
METRIC_LABELS = {'time': 'Time (s)', 'states': 'States Explored', 'backtracks': 'Backtracks'}


class PerformanceTracker:
    def __init__(self):
        # results[difficulty][algo_name] = {time, states, backtracks, solved}
        self.results = {d: {} for d in DIFFICULTIES}

    def record(self, difficulty, result):
        """Store a solver result."""
        self.results[difficulty][result['name']] = {
            'time':       result['time'],
            'states':     result['states'],
            'backtracks': result['backtracks'],
            'solved':     result['solved'],
        }

    def get_comparison_table(self, difficulty):
        """Return list of rows for display: [algo, time, states, backtracks, solved]."""
        rows = []
        for algo, data in self.results[difficulty].items():
            rows.append([
                algo,
                f"{data['time']:.4f}s",
                str(data['states']),
                str(data['backtracks']),
                '✓' if data['solved'] else '✗',
            ])
        return rows

    def render_comparison_chart(self, metric='time', width=700, height=400):
        """
        Render a bar chart comparing all algorithms across all difficulties.
        Returns raw PNG bytes.
        """
        fig, ax = plt.subplots(figsize=(width / 100, height / 100), dpi=100)
        fig.patch.set_facecolor('#1A1A2E')
        ax.set_facecolor('#16213E')

        algos = ['Backtracking', 'AC-3 + MRV', 'Forward Checking', 'Simulated Annealing']
        x = np.arange(len(DIFFICULTIES))
        bar_w = 0.2

        for i, algo in enumerate(algos):
            vals = []
            for diff in DIFFICULTIES:
                v = self.results[diff].get(algo, {}).get(metric, 0)
                vals.append(v)
            bars = ax.bar(x + i * bar_w, vals, bar_w,
                          label=algo,
                          color=ALGO_COLORS.get(algo, '#AAAAAA'),
                          alpha=0.85,
                          edgecolor='#FFFFFF22',
                          linewidth=0.5)

        ax.set_xticks(x + bar_w * 1.5)
        ax.set_xticklabels(DIFFICULTIES, color='#E0E0E0', fontsize=10)
        ax.set_ylabel(METRIC_LABELS[metric], color='#E0E0E0', fontsize=10)
        ax.set_title(f'Algorithm Comparison — {METRIC_LABELS[metric]}',
                     color='#FFFFFF', fontsize=12, fontweight='bold', pad=12)
        ax.tick_params(colors='#AAAAAA')
        ax.spines['bottom'].set_color('#FFFFFF33')
        ax.spines['left'].set_color('#FFFFFF33')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.yaxis.label.set_color('#E0E0E0')
        ax.legend(facecolor='#1A1A2E', edgecolor='#FFFFFF33',
                  labelcolor='#E0E0E0', fontsize=8)

        plt.tight_layout()
        buf = io.BytesIO()
        plt.savefig(buf, format='png', bbox_inches='tight',
                    facecolor=fig.get_facecolor())
        plt.close(fig)
        buf.seek(0)
        return buf.read()
