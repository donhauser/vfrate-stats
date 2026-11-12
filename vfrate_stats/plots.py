import seaborn as sns
from statannotations.Annotator import Annotator
import itertools

import matplotlib.pyplot as plt
import scipy.stats
import matplotlib as mpl

import numpy as np
import pandas as pd

import scipy
import sklearn

import re

from .definitions import VFRATE_SYMBOLS_SHORT, LOGO_SYMBOLS
from .loader import calculate_nominal_majority_rating, calculate_paired_rated_df, calculate_unpaired_comparison_df, create_combined
from .definitions import TREATMENT_TYPE_MAP
from .definitions import CLOSURE_MAP, VERBOSE_CLOSURE, ORGANIC_MAP, VERBOSE_ORGANIC, FULL_NAME_MAP, PVALUE_LEVELS

from .stats import compute_correlation_and_pval, get_top1_parameters, parameter_correlations

PLOT_DATA = [
    ('amplitude', ('mean', 'AmplitudeLengthRatio')),
    ('phase_closure', ('mean', 'ClosingQuotient')),
    ('phasesym', ('mean', 'WaveformSymmetryIndex')),
    ('periodicity', ('mean', 'DynamicRangeSymmetryIndex')),
    ('healthy', ('std', 'GlottisGapIndex')),
    ('video_quality', ('mean', 'SpectralFlatness')),
]

def format_parameter(x):
    return re.sub(r"([A-Z]+)", r' \g<1>', x[-1]).strip()+ ("" if x[0]=='mean' else f" ({x[0]})")

def annotated_boxplot(df, x, y, hue, annotate=True, offset_x=None, offset_y=None, **kwargs):
    ax = sns.boxplot(df, x=x, y=y, hue=hue, **kwargs)
    tmp = df.groupby([x, hue], observed=False)[y]
    medians = tmp.median()
    nobs = tmp.count()
    pair_base = nobs.unstack(-1).dropna().stack()
    amount = len(df[hue].unique())
    
    for tick, label in enumerate(ax.get_xticklabels()):
        idx1 = label.get_text()
        for j, idx2 in enumerate(ax.get_legend_handles_labels()[1]):
            if offset_x is None:
                offset_val_x = (j - 1)/amount*0.8
            else:
                offset_val_x = offset_x

            if offset_y is None:
                offset_val_y = 0.1
            else:
                offset_val_y = offset_y

            try:
                med_val = min(medians[idx1, idx2], 0.95*max(df[y]))
                num = f"n={nobs[idx1, idx2]}"
                ax.text(tick + offset_val_x, med_val+offset_val_y, num, horizontalalignment='center', size='x-small', color='w', weight='semibold')
            except KeyError:
                pass

    if annotate:

        pairs = []
        for _, sub in pair_base.groupby(level=0, observed=False):
            pairs += [x for x in itertools.combinations(sub.index, 2) if x[0][1] == 'control']

        annotator = Annotator(ax, pairs, data=df, x=x, y=y, hue=hue)
        annotator._pvalue_format.pvalue_thresholds = PVALUE_LEVELS
        annotator.configure(test='Mann-Whitney', text_format='star', loc='outside', line_height=0.01, text_offset=0.00005)
        annotator.apply_test().annotate(line_offset_to_group=0.000005, line_offset=0.00005)

    if not 'legend' in kwargs:
        handles, labels = ax.get_legend_handles_labels()
        ax.legend(handles=handles[:], labels=labels[:])
    
    return ax

def _add_heatmap_annotations(ax, names, steps, width, move=0.01):
    ax.axhline(len(names) - 4, color='white', linewidth=2)
    ax.axvline(len(names) - 4, color='white', linewidth=2)

    shift = (len(names) - 4 - 1)/2
    ax.annotate('visual feature ratings', xy=(steps*shift+move, 1+0.025), xytext=(steps*shift+move, 1+0.08),
                fontsize=14, ha='center', va='bottom', xycoords='axes fraction', 
                arrowprops=dict(arrowstyle=f'-[, widthB={steps*(len(names) - 4)*width}, lengthB=.5', lw=1.0, color='black'))
    shift = 2.5/2
    ax.annotate('fold-specific', xy=(steps*shift+move, 0-0.025 - 0.03), xytext=(steps*shift+move, 0-0.06 - 0.03),
                fontsize=10, ha='center', va='top', style='italic', xycoords='axes fraction', 
                arrowprops=dict(arrowstyle=f'-[, widthB={steps*3*width}, lengthB=.5', lw=1.0, color='black'))
    shift = 9/2
    ax.annotate('motion-severity', xy=(steps*shift+move, 0-0.025 - 0.03), xytext=(steps*shift+move, 0-0.06 - 0.03),
                fontsize=10, ha='center', va='top', style='italic', xycoords='axes fraction', 
                arrowprops=dict(arrowstyle=f'-[, widthB={steps*4.3*width}, lengthB=.5', lw=1.0, color='black'))
    shift = 15.5/2
    ax.annotate('obstruction-quality', xy=(steps*shift+move, 0-0.025 - 0.03), xytext=(steps*shift+move, 0-0.06 - 0.03),
                fontsize=10, ha='center', va='top', style='italic', xycoords='axes fraction', 
                arrowprops=dict(arrowstyle=f'-[, widthB={steps*3*width}, lengthB=.5', lw=1.0, color='black'))
    shift = 22/2
    ax.annotate('auditory-acoustic', xy=(steps*shift+move, 0-0.025 - 0.03), xytext=(steps*shift+move, 0-0.06 - 0.03),
                fontsize=10, ha='center', va='top', style='italic', xycoords='axes fraction', 
                arrowprops=dict(arrowstyle=f'-[, widthB={steps*4.3*width}, lengthB=.5', lw=1.0, color='black'))
    shift = (len(names) - 4 - 1) + 4/2
    ax.annotate('other quantities', xy=(steps*(shift)+move, 1+0.025), xytext=(steps*shift+move, 1+0.08),
                fontsize=14, ha='center', va='bottom', xycoords='axes fraction', 
                arrowprops=dict(arrowstyle=f'-[, widthB={steps*4*width}, lengthB=.5', lw=1.0, color='black'))

def hatched_correlation_heatmap(rho, pval, p=0.05, cmap='coolwarm'):
    mpl.rcParams['hatch.linewidth'] = 3.0

    significance_mask = (pval < p).to_numpy()

    rho2 = rho.copy()
    rho2[significance_mask] = np.nan

    n_rows = len(rho.index) + 1
    n_cols = len(rho.columns) + 1

    ax = sns.heatmap(rho, cmap=cmap, annot=True, fmt=".2f", mask=~significance_mask, vmin=-1, vmax=1, linewidth=.5, annot_kws={"size": 8})
    ax = sns.heatmap(rho, cmap=None, cbar=False, annot=True, fmt=".2f", mask=significance_mask, vmin=-1, vmax=1, annot_kws={"size": 8, 'color':'gray'}, alpha=0, ax=ax)
    ax.pcolor(np.arange(n_cols), np.arange(n_rows), rho2, hatch='//', alpha=1, edgecolors='white', color=None, cmap='coolwarm', vmin=-1, vmax=1)

    return ax

def feature_correlation_heatmap(mean_rated_df, group=None, n=100):
    names = FULL_NAME_MAP
    symbols = VFRATE_SYMBOLS_SHORT | LOGO_SYMBOLS

    rho, pval = compute_correlation_and_pval(mean_rated_df.set_index(['video']), group, names.keys(), symbols.keys(), n, method='spearman')
    
    rho = rho.rename(index=names, columns=symbols)
    pval = pval.rename(index=names, columns=symbols)
    
    plt.figure(figsize=(10, 8))
    sns.set(font_scale=0.8)
    sns.set_style("whitegrid")
    sns.set_palette(sns.color_palette())
    ax = hatched_correlation_heatmap(rho, pval, p=0.05)

    steps = 1/(len(names)-1)
    width = 14.5
    _add_heatmap_annotations(ax, names, steps, width)
    plt.tight_layout()

def parameter_correlation_heatmap(mean_rated_df, gat, group=None, n=100, method='spearman'):

    # Needed for precomputing the correlation (without pval is much faster)
    rho_initial = parameter_correlations(mean_rated_df, gat, group, n)

    gat2 = gat[get_top1_parameters(rho_initial)]
    parameters = gat2.columns

    combined = create_combined(mean_rated_df, gat, group)
    
    param_name_map = {"|".join(x):format_parameter(x) for x in parameters}
    combined.columns = combined.columns.map('|'.join).str.replace('rating|', '')
    symbols = VFRATE_SYMBOLS_SHORT | LOGO_SYMBOLS
    
    rho, pval = compute_correlation_and_pval(combined, group, param_name_map.keys(), symbols.keys(), n=n, method=method)

    
    rho = rho.rename(index=param_name_map, columns=symbols).sort_index()
    pval = pval.rename(index=param_name_map, columns=symbols).sort_index()

    plt.figure(figsize=(10, 8))
    
    sns.set(font_scale=0.8)
    sns.set_style("whitegrid")
    sns.set_palette(sns.color_palette())
    ax = hatched_correlation_heatmap(rho, pval, p=0.05)

    names = FULL_NAME_MAP

    steps = 1/(len(names)-1)
    width = 14.5
    move = 0.008
    _add_heatmap_annotations(ax, names, steps, width, move)

    plt.tight_layout()


def regression_plot_grid(mean_rated_df, gat):

    names = FULL_NAME_MAP

    mean_rating = mean_rated_df.set_index('video')[names.keys()]
    df_vis = pd.concat({'rating': mean_rating}, axis=1).join(gat, how='inner').reset_index()

    fig, axes = plt.subplots(3, 2, figsize=(10, 14))

    axes = axes.flatten()

    c = 0
    # Loop over the plots
    for ax, (y, x) in zip(axes, PLOT_DATA):
        tmp = pd.concat([df_vis[x], df_vis[('rating', y)]], axis=1, keys=['x', 'y']).dropna()

        poly = np.polyfit(tmp.x, tmp.y, 2)
        yhat = np.polyval(poly, tmp.x)
        
        label = f"Fitted trend: ${poly[0]:.2f}x^2{poly[1]:+.2f}x{poly[2]:+.2f}$"
        err_text = f"RMSE: ${sklearn.metrics.root_mean_squared_error(tmp.y, yhat):.2f}$, " + f"MAE: ${sklearn.metrics.mean_absolute_error(tmp.y, yhat):.2f}$, " + f"MAPE: ${sklearn.metrics.mean_absolute_percentage_error(tmp.y, yhat):.2f}$"
        
        rho = scipy.stats.spearmanr(tmp.y, yhat).statistic

        sns.regplot(x=df_vis[x], y=df_vis[('rating', y)], ax=ax, color="#265da8", order=2, line_kws=dict(color="#01afeb", linestyle='-', label=label), label=f"GAW parameter vs visual feature: $\\rho={rho:.2f}$")

        ax.set_ylabel(f"{FULL_NAME_MAP[y]} in %")
        ax.set_xlabel(format_parameter(x))

        ax.set_title(['(a)', '(b)', '(c)', '(d)', '(e)', '(f)'][c], pad=15)

        ax.plot([], [], ' ', label=err_text)
        ax.legend()

        c += 1

    plt.tight_layout()


def nominal_feature_barplots(mean_rating, rating):
    color = sns.color_palette(['gray', "#01afeb", "#265da8"])

    nominal_majority = calculate_nominal_majority_rating(rating)

    sns.set(font_scale=1)
    sns.set_style("whitegrid")
    sns.set_palette(sns.color_palette())
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    plot_configs = [
        {
            'feature': 'closure',
            'hue': 'Glottal Closure',
            'map': CLOSURE_MAP,
            'verbose_map': VERBOSE_CLOSURE,
            'title': '(a)'
        },
        {
            'feature': 'organic',
            'hue': 'Organic Anomaly',
            'map': ORGANIC_MAP,
            'verbose_map': VERBOSE_ORGANIC,
            'title': '(b)'
        }
    ]

    df_vis = mean_rating.copy()

    for i, config in enumerate(plot_configs):
        feature = config['feature']
        hue = config['hue']
        df_vis[feature] = mean_rating.index.map(dict(nominal_majority[feature])).astype("category").set_categories(config['map'].keys())
        df_vis[hue] = df_vis[feature].map(config['map'])
        df_vis[feature] = df_vis[feature].map(config['verbose_map'])

        ax = annotated_boxplot(df_vis, x=feature, y='healthy', hue=hue, palette=color, saturation=1,
                              ax=axes[i], legend=True, annotate=False, offset_x=0, offset_y=-1)
        
        ax.tick_params(axis='x')
        ax.set_ylim(0,100)
        ax.set_title(config['title'], pad=15)
        ax.set_xlabel('')
        ax.set_ylabel(FULL_NAME_MAP['healthy'] + " in %")
        ax.tick_params(axis='x', labelrotation=45)

    plt.tight_layout()

def unpaired_treatment_barplots(mean_rated_df, only_first=True):

    paired_rated_df = calculate_paired_rated_df(mean_rated_df, only_first)

    df_vis = calculate_unpaired_comparison_df(paired_rated_df)

    df_vis['treatment'] = df_vis['treatment'].map(TREATMENT_TYPE_MAP)

    sns.set(font_scale=1.2)
    sns.set_style("whitegrid")
    sns.set_palette(sns.color_palette())

    color_fau = sns.color_palette(["#265da8", "#01afeb", 'gray'])
    
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    ax = annotated_boxplot(df_vis, x='treatment', y='phase_closure', hue='prepost', palette=color_fau, saturation=1, ax=axes[0])
    ax.set_xlabel("(a)")
    ax.set_ylabel(FULL_NAME_MAP['phase_closure'] + " in %")
    ax.get_legend().remove()

    ax = annotated_boxplot(df_vis, x='treatment', y='healthy', hue='prepost', palette=color_fau, saturation=1, ax=axes[1])
    ax.tick_params(axis='x')
    ax.set_xlabel("(b)")
    ax.set_ylabel(FULL_NAME_MAP['healthy'] + " in %")

    sns.move_legend(ax, "upper left", bbox_to_anchor=(1, .6), title=None, frameon=False,)

    plt.tight_layout()