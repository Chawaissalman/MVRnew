import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
import CoolProp.CoolProp as CP
from mvr_functions import MVR_main, flash_calculation, check_flashing_pressure, MVR_heat_recovery_func

st.set_page_config(page_title="MVR Calculator", layout="wide")

# ─────────────────────────────────────────────────────────────
# CSS
# ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Step nav button overrides ── */
/* Completed steps = green tint */
div[data-testid="column"] button[kind="secondary"][data-baseweb="button"]:not([disabled]) {
    border-color: #bbf7d0 !important;
    color: #166534 !important;
    background: #f0fdf4 !important;
}
/* Active step (disabled primary) — force blue so it reads as current */
div[data-testid="column"] button[kind="primary"][disabled] {
    background: #3b82f6 !important;
    color: #fff !important;
    opacity: 1 !important;
    border-color: #3b82f6 !important;
    cursor: default !important;
}
/* Future steps (disabled secondary) — grey */
div[data-testid="column"] button[kind="secondary"][disabled] {
    background: #f8fafc !important;
    color: #cbd5e1 !important;
    border-color: #e2e8f0 !important;
    cursor: not-allowed !important;
}

.kpi-grid { display:grid; grid-template-columns:repeat(4,1fr); gap:.75rem; margin:.5rem 0 1rem; }
.kpi-card {
    background:#f8fafc; border:1px solid #e2e8f0;
    border-radius:10px; padding:.85rem 1rem;
}
.kpi-label { font-size:.7rem; color:#64748b; font-weight:500; text-transform:uppercase; letter-spacing:.05em; margin-bottom:.25rem; }
.kpi-value { font-size:1.45rem; font-weight:700; color:#0f172a; line-height:1.1; }
.kpi-unit  { font-size:.75rem; color:#64748b; margin-top:.1rem; }

.banner {
    border-radius:8px; padding:.55rem .9rem;
    font-size:.8rem; margin:.4rem 0; display:flex; align-items:center; gap:.5rem;
}
.banner-info    { background:#eff6ff; border:1px solid #bfdbfe; color:#1e40af; }
.banner-warn    { background:#fffbeb; border:1px solid #fde68a; color:#92400e; }
.banner-danger  { background:#fef2f2; border:1px solid #fecaca; color:#991b1b; }
.banner-success { background:#f0fdf4; border:1px solid #bbf7d0; color:#166534; }

/* ── Scenario cards ── */
.sc-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(210px,1fr)); gap:.75rem; margin:.5rem 0; }
.sc-card {
    background:#fff; border:1.5px solid #e2e8f0; border-radius:12px;
    padding:.85rem 1rem; position:relative; transition:box-shadow .15s;
}
.sc-card:hover { box-shadow:0 2px 12px rgba(0,0,0,.08); }
.sc-card.active { border-color:#3b82f6; background:#eff6ff; }
.sc-name { font-size:.85rem; font-weight:700; color:#0f172a; margin-bottom:.5rem;
           white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.sc-mode { font-size:.68rem; font-weight:600; text-transform:uppercase; letter-spacing:.06em;
           padding:2px 7px; border-radius:20px; display:inline-block; margin-bottom:.5rem; }
.sc-mode-vapor  { background:#dbeafe; color:#1d4ed8; }
.sc-mode-flash  { background:#fef3c7; color:#92400e; }
.sc-mode-hr     { background:#d1fae5; color:#065f46; }
.sc-row { display:flex; justify-content:space-between; font-size:.75rem;
          color:#64748b; padding:2px 0; border-bottom:1px solid #f1f5f9; }
.sc-row:last-child { border-bottom:none; }
.sc-row span:last-child { font-weight:600; color:#0f172a; }
.sc-del { position:absolute; top:.5rem; right:.6rem; font-size:.7rem;
          color:#94a3b8; cursor:pointer; background:none; border:none; padding:2px 5px;
          border-radius:4px; }
.sc-del:hover { color:#ef4444; background:#fee2e2; }

/* Compare table */
.cmp-table { width:100%; font-size:.8rem; border-collapse:collapse; }
.cmp-table th { background:#f8fafc; font-size:.72rem; font-weight:600; text-transform:uppercase;
                letter-spacing:.05em; color:#64748b; padding:.5rem .75rem;
                border-bottom:2px solid #e2e8f0; text-align:right; }
.cmp-table th:first-child { text-align:left; }
.cmp-table td { padding:.45rem .75rem; border-bottom:1px solid #f1f5f9;
                text-align:right; color:#0f172a; font-variant-numeric:tabular-nums; }
.cmp-table td:first-child { text-align:left; color:#374151; font-weight:500; }
.cmp-table tr:hover td { background:#f8fafc; }
.cmp-best  { color:#16a34a; font-weight:700; }
.cmp-worst { color:#dc2626; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────

def suction_volume(m_kgs, T_C, P_bar):
    rho = CP.PropsSI('D', 'T', T_C + 273.15, 'P', P_bar * 1e5, 'Water')
    return (m_kgs / rho) * 3600


def run_mvr(stages, P_in, T_in, m_in, P_out, att, cond, last_sh, eff_i, eff_m, default_sh=20.0):
    res = MVR_main(
        stages=stages, initial_pressure=P_in, initial_temperature=T_in,
        initial_mass_flow=m_in, final_pressure=P_out * 1.02,
        attemporation_temp=att, condensate_temp=cond,
        last_stage_superheat=last_sh, isentropic_efficiency=eff_i,
        mech_efficiency=eff_m, default_superheat=default_sh,
    )
    power   = res['total_power_mw']
    m_out   = res['current_mass_flow']
    cop     = res['cop_MVR_only']
    h_out   = res['output_enthalpy_mw']
    h_cond  = res['condensate_enthalpy_mw']
    h_in_mw = res['input_enthalpy_mw']
    heat    = h_out - h_cond
    T_out   = res['stage_temps'][-1] - 0.6
    return power, m_out, cop, heat, T_out, h_out, h_cond, h_in_mw


def step_bar(steps, current):
    """Clickable step navigator. Completed steps jump directly; future steps disabled."""
    cols = st.columns(len(steps))
    for i, (col, label) in enumerate(zip(cols, steps)):
        with col:
            if i < current:
                if st.button(f"✓ {label}", key=f"_nav_{i}",
                             use_container_width=True, help=f"Jump to {label}"):
                    st.session_state.step = i
                    st.rerun()
            elif i == current:
                st.button(f"● {label}", key=f"_nav_{i}",
                          use_container_width=True, type="primary", disabled=True)
            else:
                st.button(f"{i+1}. {label}", key=f"_nav_{i}",
                          use_container_width=True, disabled=True)


def kpi_row(metrics):
    html = '<div class="kpi-grid">'
    for label, value, unit in metrics:
        html += (f'<div class="kpi-card">'
                 f'<div class="kpi-label">{label}</div>'
                 f'<div class="kpi-value">{value}</div>'
                 f'<div class="kpi-unit">{unit}</div>'
                 f'</div>')
    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)


def banner(msg, kind="info"):
    icons = {"info": "ℹ", "warn": "⚠", "danger": "✕", "success": "✓"}
    st.markdown(
        f'<div class="banner banner-{kind}"><span>{icons.get(kind,"•")}</span>{msg}</div>',
        unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
# RESULT CHARTS
# ─────────────────────────────────────────────────────────────

def show_feasibility(P_bar, flow_tph):
    """Faithful recreation of the original feasibility chart."""
    pressure  = np.array([0.5, 1.5, 2.5, 3.5, 4.5, 5.5])
    flow_rate = np.array([20,  45,  70,  95, 120, 150])

    fig, ax = plt.subplots(figsize=(5.5, 3.8))
    fig.patch.set_facecolor('white')
    ax.set_facecolor('white')

    # Yellow band left of 0.5 bar
    ax.fill_betweenx([0, 160], 0, 0.5, color='#fff59d', alpha=0.85, zorder=1)

    # Red below the curve (no-fit zone)
    ax.fill_between(pressure, flow_rate, 0,
                    where=(pressure >= 0.5), color='#ffcdd2', alpha=0.65, zorder=1)

    # Green above the curve (good-fit zone)
    ax.fill_between(pressure, flow_rate, 160,
                    color='#c8e6c9', alpha=0.65, zorder=1)

    # Boundary line
    ax.plot(pressure, flow_rate, color='black', lw=1.8, zorder=3)

    # Vertical boundary at 0.5 bar
    ax.axvline(x=0.5, color='black', lw=1.8, zorder=3)

    # Zone labels
    ax.text(2.8, 108, 'Good SE fit',
            fontsize=11, ha='center', va='center',
            bbox=dict(boxstyle='round,pad=0.35', fc='white', ec='#9e9e9e', alpha=0.9))
    ax.text(3.8, 22, 'No SE product fit',
            fontsize=11, ha='center', va='center',
            bbox=dict(boxstyle='round,pad=0.35', fc='white', ec='#9e9e9e', alpha=0.9))

    # User operating point
    ax.plot(P_bar, flow_tph, 'ko', markersize=10, zorder=5, label='Your case')

    ax.set_xlabel('Pressure (bar)', fontsize=10)
    ax.set_ylabel('Flow rate (t/h)',  fontsize=10)
    ax.set_xlim(0, 6)
    ax.set_ylim(0, 160)
    ax.tick_params(labelsize=9)
    ax.grid(True, alpha=0.35, lw=0.6)
    ax.legend(fontsize=9, loc='upper left',
              frameon=True, framealpha=0.9, edgecolor='#bbb')
    plt.tight_layout()
    return fig


def show_ts_diagram(P_in_bar, T_in_C, P_out_bar, stages, eff_i, m_in_kgs):
    """T-S diagram with saturation dome, isobars, compression arrows, attemporation."""
    from matplotlib.lines import Line2D

    fig, ax = plt.subplots(figsize=(5.5, 3.8))
    fig.patch.set_facecolor('white')
    ax.set_facecolor('#fafafa')

    # Saturation dome
    T_triple = 273.16
    T_crit   = 647.096
    T_dome   = np.linspace(T_triple + 1, T_crit - 0.5, 300)
    s_liq, s_vap = [], []
    for T in T_dome:
        try:
            s_liq.append(CP.PropsSI('S', 'T', T, 'Q', 0, 'Water') / 1e3)
            s_vap.append(CP.PropsSI('S', 'T', T, 'Q', 1, 'Water') / 1e3)
        except Exception:
            s_liq.append(np.nan); s_vap.append(np.nan)

    T_dome_C = T_dome - 273.15
    ax.plot(s_liq, T_dome_C, color='#94a3b8', lw=1.0, zorder=1)
    ax.plot(s_vap, T_dome_C, color='#94a3b8', lw=1.0, zorder=1)

    # Isobars
    for P_iso in [P_in_bar, P_out_bar]:
        T_sat = CP.PropsSI('T', 'P', P_iso * 1e5, 'Q', 0, 'Water') - 273.15
        T_range = np.linspace(T_sat + 1, T_sat + 130, 80)
        s_iso = []
        for T in T_range:
            try:
                s_iso.append(CP.PropsSI('S', 'T', T + 273.15, 'P', P_iso * 1e5, 'Water') / 1e3)
            except Exception:
                s_iso.append(np.nan)
        ax.plot(s_iso, T_range, color='#cbd5e1', lw=0.8, ls='--', zorder=1)
        ax.text(s_iso[-1], T_range[-1] + 2, f'{P_iso:.2f} bar',
                fontsize=7, color='#94a3b8', va='bottom')

    stage_colors = ['#f59e0b', '#8b5cf6', '#06b6d4', '#84cc16']
    current_P = P_in_bar
    current_T = T_in_C + 273.15

    s_start_global = CP.PropsSI('S', 'T', current_T, 'P', current_P * 1e5, 'Water') / 1e3
    ax.plot(s_start_global, current_T - 273.15, 'o', color='#3b82f6', ms=7, zorder=5)
    ax.annotate('Inlet', (s_start_global, current_T - 273.15),
                textcoords='offset points', xytext=(6, -10),
                fontsize=7.5, color='#3b82f6')

    for stage in range(int(stages)):
        pr     = (P_out_bar / P_in_bar) ** (1.0 / stages)
        next_P = current_P * pr

        s1  = CP.PropsSI('S', 'T', current_T, 'P', current_P * 1e5, 'Water') / 1e3
        h1  = CP.PropsSI('H', 'T', current_T, 'P', current_P * 1e5, 'Water')
        h2s = CP.PropsSI('H', 'S', s1 * 1e3,  'P', next_P  * 1e5, 'Water')
        h2a = h1 + (h2s - h1) / eff_i
        T2a = CP.PropsSI('T', 'H', h2a, 'P', next_P * 1e5, 'Water')
        s2a = CP.PropsSI('S', 'T', T2a, 'P', next_P * 1e5, 'Water') / 1e3

        col = stage_colors[stage % len(stage_colors)]
        ax.annotate('', xy=(s2a, T2a - 273.15), xytext=(s1, current_T - 273.15),
                    arrowprops=dict(arrowstyle='->', color=col, lw=1.8), zorder=4)
        ax.plot(s2a, T2a - 273.15, 'o', color=col, ms=6, zorder=5)
        ax.annotate(f'Stage {stage+1}', (s2a, T2a - 273.15),
                    textcoords='offset points', xytext=(6, 4),
                    fontsize=7, color=col)

        Tsat_next = CP.PropsSI('T', 'Q', 0, 'P', next_P * 1e5, 'Water')
        target_T  = Tsat_next + (20 if stage < stages - 1 else 10)

        if T2a > target_T:
            s_att = CP.PropsSI('S', 'T', target_T, 'P', next_P * 1e5, 'Water') / 1e3
            ax.plot([s2a, s_att], [T2a - 273.15, target_T - 273.15],
                    color='#06b6d4', lw=1.4, ls='--', zorder=3)
            ax.plot(s_att, target_T - 273.15, 's', color='#06b6d4', ms=5, zorder=5)
            current_T = target_T
        else:
            current_T = T2a

        current_P = next_P

    legend_handles = [
        Line2D([0],[0], color='#94a3b8', lw=1,   label='Saturation dome'),
        Line2D([0],[0], color='#cbd5e1', lw=0.8, ls='--', label='Isobar'),
        Line2D([0],[0], color='#f59e0b', lw=1.8, label='Compression'),
        Line2D([0],[0], color='#06b6d4', lw=1.4, ls='--', label='Attemporation'),
    ]
    ax.legend(handles=legend_handles, fontsize=7.5, loc='upper left',
              frameon=True, framealpha=0.92, edgecolor='#e2e8f0')
    ax.set_xlabel('Entropy s (kJ/kg·K)', fontsize=9)
    ax.set_ylabel('Temperature T (°C)',  fontsize=9)
    ax.tick_params(labelsize=8)
    ax.spines[['top', 'right']].set_visible(False)
    ax.grid(True, alpha=0.2, lw=0.5)
    plt.tight_layout()
    return fig


def show_energy_waterfall(h_in_mw, power_mw, h_out_mw, h_cond_mw):
    """Horizontal waterfall showing energy flows."""
    heat_useful = h_out_mw - h_cond_mw

    labels = ["Inlet enthalpy", "Compressor work", "Useful heat output", "Condensate enthalpy"]
    values = [h_in_mw, power_mw, heat_useful, h_cond_mw]
    colors = ["#94a3b8", "#f87171", "#4ade80", "#60a5fa"]

    max_val = max(values) * 1.12

    fig, ax = plt.subplots(figsize=(5.5, 2.8))
    fig.patch.set_facecolor('white')
    ax.set_facecolor('white')

    y_pos = list(range(len(labels)))
    bars  = ax.barh(y_pos, values, color=colors, height=0.55,
                    edgecolor='white', linewidth=0.8)

    for bar, val in zip(bars, values):
        ax.text(val + max_val * 0.01,
                bar.get_y() + bar.get_height() / 2,
                f'{val:.2f} MW', va='center', fontsize=9,
                color='#374151', fontweight='500')

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xlim(0, max_val * 1.28)
    ax.set_xlabel('Energy (MW)', fontsize=9)
    ax.spines[['top', 'right', 'left']].set_visible(False)
    ax.tick_params(axis='x', labelsize=8)
    ax.grid(axis='x', alpha=0.25, lw=0.6)
    plt.tight_layout()
    return fig


def show_sweep_table(base_params, sweep_var, sweep_range):
    import pandas as pd

    rows = []
    for val in sweep_range:
        p = dict(base_params)
        p[sweep_var] = val
        sat_o   = CP.PropsSI('T', 'P', p['P_out'] * 1e5, 'Q', 0, 'Water') - 273.15
        last_sh = max(0.5, p['P_out'] - sat_o)
        try:
            power, m_out, cop, heat, T_out, *_ = run_mvr(
                int(p['stages']), p['P_in'], p['T_in'], p['m_in'], p['P_out'],
                p['cond'], p['cond'], last_sh, p['eff_i'], p['eff_m'])
            rows.append({
                sweep_var:        round(val, 3),
                'Power (MW)':     round(power, 3),
                'COP':            round(cop,   2),
                'Heat out (MW)':  round(heat,  3),
                'T out (°C)':     round(T_out, 1),
                'm out (kg/s)':   round(m_out, 3),
            })
        except Exception:
            pass

    if not rows:
        st.warning("No sweep results — check parameter ranges.")
        return

    df = pd.DataFrame(rows)

    def colour_cop(val):
        v = float(val)
        if v >= 20: return 'color:#16a34a;font-weight:700'
        if v >= 12: return 'color:#ca8a04;font-weight:600'
        return 'color:#dc2626;font-weight:600'

    def colour_power(val):
        v  = float(val)
        mx = df['Power (MW)'].max()
        ratio = v / mx if mx else 0
        if ratio <= 0.4: return 'color:#16a34a'
        if ratio <= 0.7: return 'color:#ca8a04'
        return 'color:#dc2626'

    st.dataframe(
        df.style.map(colour_cop, subset=['COP']).map(colour_power, subset=['Power (MW)']),
        use_container_width=True, hide_index=True)


# ─────────────────────────────────────────────────────────────
# SCENARIO HELPERS
# ─────────────────────────────────────────────────────────────

def _mode_badge_class(mode):
    if 'Flash' in mode:    return 'sc-mode-flash'
    if 'Recovery' in mode: return 'sc-mode-hr'
    return 'sc-mode-vapor'

def _mode_short(mode):
    if 'Flash' in mode:    return 'Flash'
    if 'Recovery' in mode: return 'Heat Rec.'
    return 'Vapor'

def scenario_cards(scenarios, active_idx=None):
    """Render scenario cards as HTML."""
    if not scenarios:
        return
    html = '<div class="sc-grid">'
    for i, sc in enumerate(scenarios):
        active_cls = ' active' if i == active_idx else ''
        badge_cls  = _mode_badge_class(sc['mode'])
        mode_short = _mode_short(sc['mode'])
        html += f'''<div class="sc-card{active_cls}">
            <div class="sc-name" title="{sc["name"]}">{sc["name"]}</div>
            <span class="sc-mode {badge_cls}">{mode_short}</span>
            <div class="sc-row"><span>Power</span><span>{sc["power"]:.2f} MW</span></div>
            <div class="sc-row"><span>COP</span><span>{sc["cop"]:.2f}</span></div>
            <div class="sc-row"><span>Heat out</span><span>{sc["heat"]:.2f} MW</span></div>
            <div class="sc-row"><span>P in → out</span><span>{sc["P_in"]:.2f} → {sc["P_out"]:.2f} bar</span></div>
            <div class="sc-row"><span>T out</span><span>{sc["T_out"]:.1f} °C</span></div>
            <div class="sc-row"><span>Stages / η_is</span><span>{sc["stages"]} / {sc["eff_i"]:.0%}</span></div>
        </div>'''
    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)


def scenario_compare_table(scenarios):
    """Render a side-by-side comparison table with best/worst highlighting."""
    if len(scenarios) < 2:
        st.info("Save at least 2 scenarios to compare.")
        return

    metrics = [
        ("Power (MW)",     "power",  False),   # False = lower is better
        ("COP",            "cop",    True),     # True  = higher is better
        ("Heat out (MW)",  "heat",   True),
        ("T out (°C)",     "T_out",  None),     # neutral
        ("P in (bar)",     "P_in",   None),
        ("P out (bar)",    "P_out",  None),
        ("m out (kg/s)",   "m_out",  True),
        ("Stages",         "stages", None),
        ("η isentropic",   "eff_i",  True),
    ]

    # Build header
    names_html = "".join(f"<th>{sc['name']}</th>" for sc in scenarios)
    html = f'<table class="cmp-table"><thead><tr><th>Parameter</th>{names_html}</tr></thead><tbody>'

    for label, key, higher_better in metrics:
        vals = [sc[key] for sc in scenarios]
        try:
            numeric = [float(v) for v in vals]
            best  = max(numeric) if higher_better else min(numeric)
            worst = min(numeric) if higher_better else max(numeric)
        except Exception:
            best = worst = None

        cells = ""
        for v in vals:
            try:
                fv = float(v)
                if higher_better is not None and best is not None:
                    if fv == best  and len(set(numeric)) > 1: css = ' class="cmp-best"'
                    elif fv == worst and len(set(numeric)) > 1: css = ' class="cmp-worst"'
                    else: css = ''
                else:
                    css = ''
                # Format nicely
                if key in ('stages',):       disp = str(int(fv))
                elif key == 'eff_i':          disp = f'{fv:.0%}'
                else:                         disp = f'{fv:.2f}'
            except Exception:
                css  = ''
                disp = str(v)
            cells += f'<td{css}>{disp}</td>'

        html += f'<tr><td>{label}</td>{cells}</tr>'

    html += '</tbody></table>'
    st.markdown(html, unsafe_allow_html=True)
    st.caption("🟢 Green = best value in row · 🔴 Red = worst value in row (where direction matters)")


def render_sidebar_scenarios():
    """Sidebar panel listing saved scenarios with delete buttons."""
    scenarios = st.session_state.scenarios
    with st.sidebar:
        st.markdown("### 💾 Saved scenarios")
        if not scenarios:
            st.caption("No scenarios saved yet. Run a calculation and click **Save scenario**.")
            return
        for i, sc in enumerate(scenarios):
            col_name, col_del = st.columns([5, 1])
            col_name.markdown(f"**{i+1}.** {sc['name']}")
            if col_del.button("✕", key=f"del_sc_{i}", help="Delete this scenario"):
                st.session_state.scenarios.pop(i)
                st.rerun()
        st.divider()
        if st.button("🗑️ Clear all scenarios", use_container_width=True):
            st.session_state.scenarios = []
            st.rerun()


# ─────────────────────────────────────────────────────────────
# SESSION STATE
# ─────────────────────────────────────────────────────────────
if 'step'      not in st.session_state: st.session_state.step      = 0
if 'results'   not in st.session_state: st.session_state.results   = None
if 'inputs'    not in st.session_state: st.session_state.inputs    = {}
if 'scenarios' not in st.session_state: st.session_state.scenarios = []   # list of dicts

STEPS = ["Source", "Inlet", "Outlet", "Parameters", "Results"]

st.title("MVR Heat Pump Calculator")
render_sidebar_scenarios()
step_bar(STEPS, st.session_state.step)
inp = st.session_state.inputs


# ════════════════════════════════════════
# STEP 0 — Source type
# ════════════════════════════════════════
if st.session_state.step == 0:
    st.subheader("Step 1 · Choose the vapor source configuration")

    mode = inp.get('mode', 'MVR with Vapor')
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("💨  MVR with Vapor\n\nDirect steam/vapor inlet",
                     use_container_width=True,
                     type="primary" if mode == 'MVR with Vapor' else "secondary"):
            inp['mode'] = 'MVR with Vapor'; st.rerun()
    with c2:
        if st.button("⚡  MVR with Flash\n\nFlash hot liquid → vapor",
                     use_container_width=True,
                     type="primary" if mode == 'MVR with Flash' else "secondary"):
            inp['mode'] = 'MVR with Flash'; st.rerun()
    with c3:
        if st.button("♻️  MVR with Heat Recovery\n\nHX generates cold-side vapor",
                     use_container_width=True,
                     type="primary" if mode == 'MVR with Heat Recovery' else "secondary"):
            inp['mode'] = 'MVR with Heat Recovery'; st.rerun()

    img_map = {'MVR with Vapor': 'mvr-vap.png', 'MVR with Flash': 'mvr.png',
               'MVR with Heat Recovery': 'mvr-kb.png'}
    st.image(img_map[mode], width=400)

    st.divider()
    detail_choice = st.radio("Calculation mode",
                             ["Quick — fixed standard defaults", "Detailed — full parameter control"],
                             horizontal=True,
                             index=0 if inp.get('detail', 'Quick') == 'Quick' else 1)
    inp['detail'] = 'Quick' if detail_choice.startswith('Quick') else 'Detailed'

    _, btn_col = st.columns([5, 1])
    with btn_col:
        if st.button("Next →", type="primary", use_container_width=True):
            st.session_state.step = 1; st.rerun()


# ════════════════════════════════════════
# STEP 1 — Inlet
# ════════════════════════════════════════
elif st.session_state.step == 1:
    mode = inp.get('mode', 'MVR with Vapor')
    st.subheader(f"Step 2 · Inlet conditions")

    if mode == 'MVR with Vapor':
        c1, c2, c3 = st.columns(3)
        with c1:
            P_vapor = st.number_input("Vapor pressure (bar)", value=inp.get('P_vapor', 1.0),
                                      min_value=0.15, max_value=59.0, format="%.2f")
        sat_in = CP.PropsSI('T', 'P', P_vapor * 1e5, 'Q', 0, 'Water') - 273.15
        with c2:
            T_vapor = st.number_input("Vapor temperature (°C)",
                                      value=max(inp.get('T_vapor', round(sat_in + 3.0, 1)), round(sat_in + 3.0, 1)),
                                      min_value=round(sat_in + 3.0, 1), format="%.2f",
                                      help=f"Saturation = {sat_in:.1f} °C · min 3 °C superheat required")
        with c3:
            m_vapor = st.number_input("Mass flow (kg/s)", value=inp.get('m_vapor', 1.0),
                                      min_value=0.01, format="%.2f")
        sv = suction_volume(m_vapor, T_vapor, P_vapor)
        kind = "success" if sv >= 30000 else "warn"
        banner(f"Suction volume: <strong>{sv:,.0f} m³/h</strong>"
               + (" ✓" if sv >= 30000 else " — below 30 000 m³/h minimum"), kind)
        inp.update(P_vapor=P_vapor, T_vapor=T_vapor, m_vapor=m_vapor)

    elif mode == 'MVR with Flash':
        c1, c2, c3 = st.columns(3)
        with c1:
            m_liq = st.number_input("Liquid mass flow (kg/s)", value=inp.get('m_liq', 100.0),
                                    min_value=0.01, format="%.2f")
        with c2:
            P_liq = st.number_input("Liquid pressure (bar)", value=inp.get('P_liq', 5.0),
                                    min_value=1.0, max_value=60.0, format="%.2f")
        T_sat_liq = CP.PropsSI('T', 'P', P_liq * 1e5, 'Q', 0, 'Water') - 273.15
        with c3:
            T_liq = st.number_input("Liquid temperature (°C)",
                                    value=min(inp.get('T_liq', 95.0), round(T_sat_liq - 1.0, 1)),
                                    min_value=60.0, max_value=round(T_sat_liq - 0.5, 2), format="%.2f")
        banner(f"Saturation at {P_liq:.2f} bar = {T_sat_liq:.1f} °C · liquid is {T_sat_liq - T_liq:.1f} °C sub-cooled", "info")
        inp.update(m_liq=m_liq, P_liq=P_liq, T_liq=T_liq)

    elif mode == 'MVR with Heat Recovery':
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            m_liq = st.number_input("Liquid mass flow (kg/s)", value=inp.get('m_liq', 100.0),
                                    min_value=0.01, format="%.2f")
        with c2:
            P_liq = st.number_input("Liquid pressure (bar)", value=inp.get('P_liq', 5.0),
                                    min_value=1.0, max_value=60.0, format="%.2f")
        T_sat_liq = CP.PropsSI('T', 'P', P_liq * 1e5, 'Q', 0, 'Water') - 273.15
        with c3:
            T_liq = st.number_input("Liquid temperature (°C)",
                                    value=min(inp.get('T_liq', 95.0), round(T_sat_liq - 1.0, 1)),
                                    min_value=60.0, max_value=round(T_sat_liq - 0.5, 2), format="%.2f")
        with c4:
            T_hot_out = st.number_input("Hot water outlet (°C)",
                                        value=min(inp.get('T_hot_out', 80.0), round(T_liq - 1.0, 1)),
                                        min_value=60.0, max_value=round(T_liq - 1.0, 2), format="%.2f",
                                        help="Temperature of hot stream leaving the heat exchanger")
        dt = T_liq - T_hot_out
        if dt < 4:
            banner(f"Temperature drop only {dt:.1f} °C — increase setback to at least 4 °C", "danger")
        else:
            banner(f"HX hot-side ΔT = {dt:.1f} °C", "info")
        inp.update(m_liq=m_liq, P_liq=P_liq, T_liq=T_liq, T_hot_out=T_hot_out)

    _has_results = inp.get('has_results', False)
    if _has_results:
        nav1, nav2, nav3 = st.columns([1, 1, 1])
        with nav1:
            if st.button("← Source", use_container_width=True): st.session_state.step = 0; st.rerun()
        with nav2:
            if st.button("Next →", use_container_width=True): st.session_state.step = 2; st.rerun()
        with nav3:
            if st.button("⚡ Recalculate", type="primary", use_container_width=True,
                         help="Save these inputs and jump straight to results"):
                st.session_state.step = 4; st.rerun()
    else:
        nav1, _, nav2 = st.columns([1, 5, 1])
        with nav1:
            if st.button("← Source", use_container_width=True): st.session_state.step = 0; st.rerun()
        with nav2:
            if st.button("Next →", type="primary", use_container_width=True): st.session_state.step = 2; st.rerun()


# ════════════════════════════════════════
# STEP 2 — Outlet
# ════════════════════════════════════════
elif st.session_state.step == 2:
    st.subheader("Step 3 · Outlet conditions")
    c1, c2 = st.columns(2)
    with c1:
        P_outlet = st.number_input("Outlet pressure (bar)", value=inp.get('P_outlet', 3.5),
                                   min_value=0.16, max_value=60.0, format="%.2f")
    sat_out = CP.PropsSI('T', 'P', P_outlet * 1e5, 'Q', 0, 'Water') - 273.15
    with c2:
        T_outlet = st.number_input("Outlet temperature (°C)",
                                   value=max(inp.get('T_outlet', round(sat_out + 10.0, 1)), round(sat_out, 1)),
                                   min_value=round(sat_out, 1), max_value=331.0, format="%.2f",
                                   help=f"Sat. temp at {P_outlet:.2f} bar = {sat_out:.1f} °C")
    banner(f"Outlet superheat: <strong>{T_outlet - sat_out:.1f} °C</strong> above saturation", "info")
    inp.update(P_outlet=P_outlet, T_outlet=T_outlet)

    _has_results = inp.get('has_results', False)
    if _has_results:
        nav1, nav2, nav3 = st.columns([1, 1, 1])
        with nav1:
            if st.button("← Inlet", use_container_width=True): st.session_state.step = 1; st.rerun()
        with nav2:
            if st.button("Next →", use_container_width=True): st.session_state.step = 3; st.rerun()
        with nav3:
            if st.button("⚡ Recalculate", type="primary", use_container_width=True,
                         help="Save these inputs and jump straight to results"):
                st.session_state.step = 4; st.rerun()
    else:
        nav1, _, nav2 = st.columns([1, 5, 1])
        with nav1:
            if st.button("← Inlet", use_container_width=True): st.session_state.step = 1; st.rerun()
        with nav2:
            if st.button("Next →", type="primary", use_container_width=True): st.session_state.step = 3; st.rerun()


# ════════════════════════════════════════
# STEP 3 — Parameters
# ════════════════════════════════════════
elif st.session_state.step == 3:
    st.subheader("Step 4 · MVR parameters")
    detail = inp.get('detail', 'Quick')

    if detail == 'Quick':
        banner("Quick mode · 2 stages · η_is = 0.80 · η_mech = 0.95 · T_cond = 90 °C · pinch/temp_diff = 5 °C", "info")
        inp.update(stages=2, cond_temp=90.0, eff_i=0.80, eff_m=0.95)
        mode = inp.get('mode', 'MVR with Vapor')
        if mode == 'MVR with Flash':
            fp, _ = check_flashing_pressure(inp['T_liq'], 5.0)
            inp['flash_pressure'] = fp if fp else 0.5
        elif mode == 'MVR with Heat Recovery':
            inp['pinch'] = 5.0
    else:
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            stages = st.number_input("Stages", value=int(inp.get('stages', 2)),
                                     min_value=1, max_value=8, step=1)
        with c2:
            cond_temp = st.number_input("Condensate temp (°C)", value=inp.get('cond_temp', 90.0),
                                        min_value=30.0, max_value=200.0, format="%.1f")
        with c3:
            eff_i = st.number_input("Isentropic efficiency", value=inp.get('eff_i', 0.80),
                                    min_value=0.60, max_value=1.0, format="%.2f")
        with c4:
            eff_m = st.number_input("Mechanical efficiency", value=inp.get('eff_m', 0.95),
                                    min_value=0.80, max_value=1.0, format="%.2f")
        inp.update(stages=stages, cond_temp=cond_temp, eff_i=eff_i, eff_m=eff_m)

        mode = inp.get('mode', 'MVR with Vapor')
        if mode == 'MVR with Flash':
            st.divider()
            fp = st.number_input("Flash drum pressure (bar)",
                                 value=inp.get('flash_pressure', 0.5),
                                 min_value=0.15, max_value=round(inp.get('P_outlet', 3.5) - 0.01, 2),
                                 format="%.2f")
            inp['flash_pressure'] = fp
        elif mode == 'MVR with Heat Recovery':
            st.divider()
            pinch = st.number_input("HX pinch temperature (°C)", value=inp.get('pinch', 5.0),
                                    min_value=3.0, format="%.1f")
            inp['pinch'] = pinch

    _has_results = inp.get('has_results', False)
    if _has_results:
        nav1, nav2, nav3 = st.columns([1, 1, 1])
        with nav1:
            if st.button("← Outlet", use_container_width=True): st.session_state.step = 2; st.rerun()
        with nav2:
            if st.button("Next →", use_container_width=True): st.session_state.step = 4; st.rerun()
        with nav3:
            if st.button("⚡ Recalculate", type="primary", use_container_width=True,
                         help="Save these inputs and jump straight to results"):
                st.session_state.step = 4; st.rerun()
    else:
        nav1, _, nav2 = st.columns([1, 5, 1])
        with nav1:
            if st.button("← Outlet", use_container_width=True): st.session_state.step = 2; st.rerun()
        with nav2:
            if st.button("⚡ Calculate", type="primary", use_container_width=True): st.session_state.step = 4; st.rerun()


# ════════════════════════════════════════
# STEP 4 — Results
# ════════════════════════════════════════
elif st.session_state.step == 4:
    # Mark that we have been to results at least once (enables Recalculate on edit steps)
    inp['has_results'] = True

    # ── Top action bar — jump to any step or start fresh ────────────
    ta1, ta2, ta3, ta4, ta5, ta6 = st.columns([2.2, 1, 1, 1, 1, 1.1])
    with ta1:
        st.markdown("### Results")
    with ta2:
        if st.button("✏️ Source", use_container_width=True,
                     help="Jump back to: source type & calculation mode"):
            st.session_state.step = 0; st.rerun()
    with ta3:
        if st.button("✏️ Inlet", use_container_width=True,
                     help="Jump back to: inlet conditions"):
            st.session_state.step = 1; st.rerun()
    with ta4:
        if st.button("✏️ Outlet", use_container_width=True,
                     help="Jump back to: outlet pressure & temperature"):
            st.session_state.step = 2; st.rerun()
    with ta5:
        if st.button("✏️ Params", use_container_width=True,
                     help="Jump back to: stages, efficiencies, condensate temp"):
            st.session_state.step = 3; st.rerun()
    with ta6:
        if st.button("🔄 New calc", use_container_width=True, type="primary",
                     help="Clear all inputs and start a new calculation"):
            st.session_state.step = 0
            st.session_state.inputs = {}
            st.rerun()
    st.divider()

    mode     = inp.get('mode', 'MVR with Vapor')
    P_outlet = inp['P_outlet']
    T_outlet = inp['T_outlet']
    sat_out  = CP.PropsSI('T', 'P', P_outlet * 1e5, 'Q', 0, 'Water') - 273.15
    last_sh  = max(0.5, T_outlet - sat_out)
    stages   = int(inp.get('stages', 2))
    cond     = inp.get('cond_temp', 90.0)
    eff_i    = inp.get('eff_i', 0.80)
    eff_m    = inp.get('eff_m', 0.95)

    # ── Resolve inlet ─────────────────────────────────────────────
    error_msg = None
    P_mvr_in = T_mvr_in = m_mvr_in = None

    try:
        if mode == 'MVR with Vapor':
            P_mvr_in = inp['P_vapor']
            T_mvr_in = inp['T_vapor']
            m_mvr_in = inp['m_vapor']

        elif mode == 'MVR with Flash':
            fp = inp.get('flash_pressure', 0.5)
            m_vap, _, T_flash, P_flash, Q_flash = flash_calculation(
                inp['m_liq'], inp['T_liq'] + 273.15, inp['P_liq'] * 1e5, fp * 1e5)
            if m_vap <= 0:
                error_msg = "No vapor produced at this flash pressure — reduce it."
            else:
                P_mvr_in = fp
                T_mvr_in = T_flash + 3.0
                m_mvr_in = m_vap
                banner(f"Flash drum → <strong>{m_vap:.2f} kg/s</strong> vapor at "
                       f"{T_flash:.1f} °C, {fp:.2f} bar ({Q_flash:.2f} MWth)", "info")

        elif mode == 'MVR with Heat Recovery':
            pinch = inp.get('pinch', 5.0)
            lp, _ = check_flashing_pressure(inp['T_hot_out'], pinch)
            if lp is None or lp < 0.15:
                error_msg = f"Cold-side pressure ({lp:.3f} bar) below 0.15 bar minimum."
            else:
                Q, T_out_hot, m_cold, _, T_out_cold, _, _ = MVR_heat_recovery_func(
                    inp['m_liq'], inp['T_liq'], inp['P_liq'], pinch, lp)
                P_mvr_in = lp
                T_mvr_in = T_out_cold + 3.0
                m_mvr_in = m_cold
                banner(f"HX → <strong>{m_cold:.2f} kg/s</strong> vapor at "
                       f"{T_out_cold:.1f} °C, {lp:.2f} bar · HX duty {Q:.2f} MW", "info")

    except Exception as e:
        error_msg = str(e)

    if error_msg:
        banner(error_msg, "danger")
        if st.button("← Parameters", use_container_width=False): st.session_state.step = 3; st.rerun()
        st.stop()

    if P_outlet <= P_mvr_in:
        banner("Outlet pressure must be higher than MVR inlet pressure.", "danger")
        if st.button("← Outlet", use_container_width=False): st.session_state.step = 2; st.rerun()
        st.stop()

    sv = suction_volume(m_mvr_in, T_mvr_in, P_mvr_in)
    if sv < 30000:
        banner(f"Suction volume {sv:,.0f} m³/h is below 30 000 m³/h minimum — proceed with caution.", "warn")

    # ── Run MVR ───────────────────────────────────────────────────
    try:
        power, m_out, cop, heat, T_out_calc, h_out_mw, h_cond_mw, h_in_mw = run_mvr(
            stages, P_mvr_in, T_mvr_in, m_mvr_in, P_outlet,
            cond, cond, last_sh, eff_i, eff_m)
    except Exception as e:
        banner(f"Calculation error: {e}", "danger")
        st.stop()

    if T_out_calc < T_outlet - 0.5:
        banner(f"Requested outlet {T_outlet:.1f} °C — max achievable: {T_out_calc:.1f} °C", "warn")

    # ── KPI cards ─────────────────────────────────────────────────
    st.markdown("#### Key performance indicators")
    kpi_row([
        ("Power required",   f"{power:.2f}", "MW"),
        ("COP",              f"{cop:.2f}",   "—"),
        ("Heat output",      f"{heat:.2f}",  "MW"),
        ("Mass flow out",    f"{m_out:.2f}", "kg/s"),
    ])
    kpi_row([
        ("Inlet temp",       f"{T_mvr_in:.1f}",  "°C"),
        ("Outlet pressure",  f"{P_outlet:.2f}",  "bar"),
        ("Outlet temp",      f"{T_out_calc:.1f}", "°C"),
        ("Suction volume",   f"{sv:,.0f}",       "m³/h"),
    ])

    st.divider()

    # ── Result tabs ───────────────────────────────────────────────
    tab_feas, tab_ts, tab_energy, tab_sweep = st.tabs([
        "📊 Feasibility chart",
        "🌡️ T-S diagram",
        "⚡ Energy balance",
        "📋 Parametric sweep",
    ])

    with tab_feas:
        st.markdown("Operating point plotted against the SE product feasibility envelope.")
        col_f1, col_f2 = st.columns([3, 2])
        with col_f1:
            _fig = show_feasibility(P_mvr_in, m_out * 3.6)
            st.pyplot(_fig, use_container_width=True)
            plt.close(_fig)
        with col_f2:
            st.markdown("**Your operating point**")
            st.markdown(f"- Suction pressure: **{P_mvr_in:.2f} bar**")
            st.markdown(f"- Flow rate: **{m_out * 3.6:.1f} t/h**")
            flow_boundary = float(np.interp(
                P_mvr_in, [0.5, 1.5, 2.5, 3.5, 4.5, 5.5], [20, 45, 70, 95, 120, 150]))
            if P_mvr_in < 0.5:
                zone, zone_color = "yellow zone (P < 0.5 bar)", "⚠️"
            elif m_out * 3.6 > flow_boundary:
                zone, zone_color = "green zone — good SE fit", "✅"
            else:
                zone, zone_color = "red zone — no SE product fit", "❌"
            st.markdown(f"- Zone: {zone_color} **{zone}**")

    with tab_ts:
        st.markdown("Compression path on the water T-S diagram. Dashed cyan lines = attemporation.")
        col_t1, col_t2 = st.columns([3, 2])
        with col_t1:
            try:
                _fig = show_ts_diagram(P_mvr_in, T_mvr_in, P_outlet, stages, eff_i, m_mvr_in)
                st.pyplot(_fig, use_container_width=True)
                plt.close(_fig)
            except Exception as e:
                st.error(f"T-S diagram error: {e}")
        with col_t2:
            st.markdown("**Compression summary**")
            st.markdown(f"- Stages: **{stages}**")
            st.markdown(f"- Isentropic efficiency: **{eff_i:.0%}**")
            pr = P_outlet / P_mvr_in
            st.markdown(f"- Overall pressure ratio: **{pr:.2f}×**")
            st.markdown(f"- Per-stage ratio: **{pr ** (1/stages):.2f}×**")
            sat_in_ts = CP.PropsSI('T', 'P', P_mvr_in * 1e5, 'Q', 0, 'Water') - 273.15
            st.markdown(f"- Inlet superheat: **{T_mvr_in - sat_in_ts:.1f} °C**")

    with tab_energy:
        st.markdown("Energy entering and leaving the system — useful for sanity-checking the balance.")
        col_e1, col_e2 = st.columns([3, 2])
        with col_e1:
            _fig = show_energy_waterfall(h_in_mw, power, h_out_mw, h_cond_mw)
            st.pyplot(_fig, use_container_width=True)
            plt.close(_fig)
        with col_e2:
            balance = h_in_mw + power - h_out_mw
            st.markdown("**Balance breakdown**")
            st.markdown(f"- Inlet enthalpy: **{h_in_mw:.3f} MW**")
            st.markdown(f"- + Compressor work: **+{power:.3f} MW**")
            st.markdown(f"- = Outlet enthalpy: **{h_out_mw:.3f} MW**")
            st.markdown(f"- Useful heat (out − cond): **{heat:.3f} MW**")
            st.markdown(f"- Residual: **{balance:.4f} MW**")
            if abs(balance) < 0.05:
                banner("Energy balance checks out ✓", "success")
            else:
                banner(f"Residual {balance:.3f} MW — verify inputs", "warn")

    with tab_sweep:
        st.markdown("Vary one parameter across a range and compare all outputs in one table.")
        sc1, sc2, sc3 = st.columns(3)
        with sc1:
            sweep_var = st.selectbox(
                "Sweep variable",
                ['P_out', 'stages', 'eff_i', 'm_in'],
                format_func=lambda x: {
                    'P_out': 'Outlet pressure (bar)',
                    'stages': 'Number of stages',
                    'eff_i': 'Isentropic efficiency',
                    'm_in': 'Inlet mass flow (kg/s)',
                }[x])
        var_defaults = {
            'P_out':  (round(max(P_mvr_in + 0.2, 1.0), 2), round(min(P_outlet * 2, 15.0), 2), 8),
            'stages': (1,    8,    7),
            'eff_i':  (0.60, 0.95, 8),
            'm_in':   (round(max(0.1, m_mvr_in * 0.3), 2), round(m_mvr_in * 2.5, 2), 8),
        }
        lo, hi, n = var_defaults[sweep_var]
        with sc2:
            sweep_lo = st.number_input("Range min", value=float(lo), format="%.3f")
        with sc3:
            sweep_hi = st.number_input("Range max", value=float(hi), format="%.3f")

        if sweep_var == 'stages':
            sweep_range = list(range(int(sweep_lo), int(sweep_hi) + 1))
        else:
            sweep_range = np.linspace(sweep_lo, sweep_hi, n).tolist()

        base_params = dict(
            stages=stages, P_in=P_mvr_in, T_in=T_mvr_in, m_in=m_mvr_in,
            P_out=P_outlet, cond=cond, eff_i=eff_i, eff_m=eff_m)
        show_sweep_table(base_params, sweep_var, sweep_range)

    st.divider()

    # ── Save scenario ─────────────────────────────────────────────
    st.markdown("#### 💾 Save this scenario")
    sv_col1, sv_col2 = st.columns([3, 1])
    with sv_col1:
        # Suggest a default name based on mode + key params
        default_name = (f"{_mode_short(mode)} · "
                        f"P{P_mvr_in:.1f}→{P_outlet:.1f}bar · "
                        f"η{eff_i:.0%}")
        sc_name = st.text_input("Scenario name", value=default_name,
                                placeholder="e.g. Base case / High efficiency / Low pressure",
                                label_visibility="collapsed")
    with sv_col2:
        if st.button("💾 Save scenario", type="primary", use_container_width=True):
            if sc_name.strip():
                new_sc = dict(
                    name    = sc_name.strip(),
                    mode    = mode,
                    power   = round(power,   3),
                    cop     = round(cop,     2),
                    heat    = round(heat,    3),
                    T_out   = round(T_out_calc, 1),
                    P_in    = round(P_mvr_in,   2),
                    P_out   = round(P_outlet,   2),
                    m_out   = round(m_out,   3),
                    stages  = stages,
                    eff_i   = eff_i,
                    eff_m   = eff_m,
                    T_in    = round(T_mvr_in,   1),
                    m_in    = round(m_mvr_in,   3),
                    h_in    = round(h_in_mw,    3),
                    h_out   = round(h_out_mw,   3),
                    h_cond  = round(h_cond_mw,  3),
                    inputs  = dict(inp),           # snapshot of all wizard inputs
                )
                # Prevent duplicate names
                existing_names = [s['name'] for s in st.session_state.scenarios]
                if sc_name.strip() in existing_names:
                    banner(f"A scenario named '{sc_name.strip()}' already exists — rename it first.", "warn")
                else:
                    st.session_state.scenarios.append(new_sc)
                    banner(f"Scenario <strong>{sc_name.strip()}</strong> saved! "
                           f"({len(st.session_state.scenarios)} total)", "success")
                    st.rerun()
            else:
                banner("Please enter a name before saving.", "warn")

    # ── Compare tab (shown when ≥1 scenario saved) ────────────────
    if st.session_state.scenarios:
        st.divider()
        st.markdown("#### 📐 Scenario comparison")
        n_sc = len(st.session_state.scenarios)

        # Find which index (if any) matches the current result
        current_idx = None
        for i, sc in enumerate(st.session_state.scenarios):
            if (abs(sc['power'] - power) < 0.01 and
                abs(sc['cop']   - cop)   < 0.05 and
                sc['mode'] == mode):
                current_idx = i

        scenario_cards(st.session_state.scenarios, active_idx=current_idx)

        if n_sc >= 2:
            st.markdown("##### Side-by-side metrics")
            scenario_compare_table(st.session_state.scenarios)

            # Comparison chart: COP and Power bars
            st.markdown("##### Visual comparison")
            ch_col1, ch_col2 = st.columns(2)

            with ch_col1:
                fig_cmp, ax_cmp = plt.subplots(figsize=(4.5, max(2.0, n_sc * 0.55 + 0.8)))
                fig_cmp.patch.set_facecolor('white')
                names  = [sc['name'] for sc in st.session_state.scenarios]
                cops   = [sc['cop']  for sc in st.session_state.scenarios]
                _pal2 = ['#3b82f6','#f59e0b','#10b981','#ef4444','#8b5cf6',
                          '#06b6d4','#f97316','#84cc16','#ec4899','#6366f1']
                colors = [_pal2[i % len(_pal2)] for i in range(len(st.session_state.scenarios))]
                bars = ax_cmp.barh(names, cops, color=colors, height=0.55, edgecolor='white')
                for bar, val in zip(bars, cops):
                    ax_cmp.text(val + max(cops) * 0.01,
                                bar.get_y() + bar.get_height() / 2,
                                f'{val:.2f}', va='center', fontsize=8.5)
                ax_cmp.set_xlabel('COP', fontsize=9)
                ax_cmp.spines[['top', 'right', 'left']].set_visible(False)
                ax_cmp.tick_params(labelsize=8)
                ax_cmp.grid(axis='x', alpha=0.25, lw=0.6)
                ax_cmp.set_title('COP comparison', fontsize=9, pad=6)
                plt.tight_layout()
                st.pyplot(fig_cmp, use_container_width=True)
                plt.close(fig_cmp)

            with ch_col2:
                fig_pw, ax_pw = plt.subplots(figsize=(4.5, max(2.0, n_sc * 0.55 + 0.8)))
                fig_pw.patch.set_facecolor('white')
                powers = [sc['power'] for sc in st.session_state.scenarios]
                heats  = [sc['heat']  for sc in st.session_state.scenarios]
                y      = np.arange(len(names))
                w      = 0.35
                _bar_colors = [_pal2[i % len(_pal2)] for i in range(len(st.session_state.scenarios))]
                ax_pw.barh(y - w/2, powers, w, color=_bar_colors, label='Power (MW)',    edgecolor='white', alpha=0.75)
                ax_pw.barh(y + w/2, heats,  w, color=_bar_colors, label='Heat out (MW)', edgecolor='white', alpha=1.0)
                ax_pw.set_yticks(y)
                ax_pw.set_yticklabels(names, fontsize=8)
                ax_pw.set_xlabel('MW', fontsize=9)
                ax_pw.legend(fontsize=8, frameon=False)
                ax_pw.spines[['top', 'right', 'left']].set_visible(False)
                ax_pw.tick_params(labelsize=8)
                ax_pw.grid(axis='x', alpha=0.25, lw=0.6)
                ax_pw.set_title('Power vs heat output', fontsize=9, pad=6)
                plt.tight_layout()
                st.pyplot(fig_pw, use_container_width=True)
                plt.close(fig_pw)

            # Feasibility chart with all scenarios
            st.markdown("##### All scenarios on feasibility chart")
            fig_all, ax_all = plt.subplots(figsize=(6, 4))
            fig_all.patch.set_facecolor('white'); ax_all.set_facecolor('white')
            pressure_b  = np.array([0.5, 1.5, 2.5, 3.5, 4.5, 5.5])
            flow_rate_b = np.array([20,  45,  70,  95, 120, 150])
            ax_all.fill_betweenx([0, 160], 0, 0.5, color='#fff59d', alpha=0.85, zorder=1)
            ax_all.fill_between(pressure_b, flow_rate_b, 0,
                                where=(pressure_b >= 0.5), color='#ffcdd2', alpha=0.65, zorder=1)
            ax_all.fill_between(pressure_b, flow_rate_b, 160, color='#c8e6c9', alpha=0.65, zorder=1)
            ax_all.plot(pressure_b, flow_rate_b, color='black', lw=1.8, zorder=3)
            ax_all.axvline(x=0.5, color='black', lw=1.8, zorder=3)
            ax_all.text(2.8, 108, 'Good SE fit', fontsize=10, ha='center', va='center',
                        bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='#9e9e9e', alpha=0.9))
            ax_all.text(3.8,  22, 'No SE product fit', fontsize=10, ha='center', va='center',
                        bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='#9e9e9e', alpha=0.9))
            _pal = ['#3b82f6','#f59e0b','#10b981','#ef4444','#8b5cf6',
                     '#06b6d4','#f97316','#84cc16','#ec4899','#6366f1']
            for i, sc in enumerate(st.session_state.scenarios):
                _col = _pal[i % len(_pal)]
                ax_all.plot(sc['P_in'], sc['m_out'] * 3.6,
                            'o', color=_col, ms=10, zorder=5,
                            markeredgecolor='white', markeredgewidth=1.2,
                            label=sc['name'])
            ax_all.set_xlabel('Pressure (bar)', fontsize=10)
            ax_all.set_ylabel('Flow rate (t/h)', fontsize=10)
            ax_all.set_xlim(0, 6); ax_all.set_ylim(0, 160)
            ax_all.grid(True, alpha=0.3, lw=0.5)
            ax_all.legend(fontsize=8, loc='upper left', frameon=True,
                          framealpha=0.92, edgecolor='#ccc')
            plt.tight_layout()
            st.pyplot(fig_all, use_container_width=True)
            plt.close(fig_all)
