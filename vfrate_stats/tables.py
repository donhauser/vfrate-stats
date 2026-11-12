import numpy as np
import pandas as pd
import itertools

from .definitions import VFRATE_NAMES_SHORT, VFRATE_SIDE_MAP, VFRATE_SHORT_MAP, VFRATE_SYMBOLS_SHORT, TREATMENT_TYPE_MAP, POST_TIMESLOTS, NOMINAL_SYMBOLS_MAP, NOMINAL_SHORT_MAP
from .loader import calculate_paired_rated_df
from .stats import calculate_absolute_stats, calculate_prepost_stats, compute_cohen_intra, calculate_icc, calculate_intra_icc, compute_correlation_and_pval, compute_fleiss_kappa, parameter_correlations


def color_correlation_cells(data):
    """
    Returns a DataFrame with CSS background-color styles based on a boolean mask.
    """
    # Create a new DataFrame of the same shape, initialized with empty strings
    # This DataFrame will hold the CSS style strings
    styled_df = pd.DataFrame('', index=data.index, columns=data.columns)

    abs_data = abs(data)

    # Mark highest correlation
    styled_df[abs_data == abs_data.max()] = 'font-weight: bold;'
    
    styled_df[abs_data >= 0.3] += 'background-color: #fff3cd;'
    
    return styled_df


def mark_cells(data, p):
    """
    Returns a DataFrame with CSS background-color styles based on a boolean mask.
    """
    marked = data.copy().astype(str)
    
    # Define the significance stars
    stars = np.full(p.shape, '', dtype=object)
    stars[p < 0.05] = '*'
    stars[p < 0.01] = '**'
    stars[p < 0.001] = '***'

    # Append stars to the corresponding cells
    marked = marked + stars

    return marked.style.map(
        lambda x: 'font-weight: bold; background-color: #fff3cd;' if '*' in x else ''
    )

def _calculate_intra_nominal(rating, retest):

    tmp = []

    for feature in ['closure', 'single_organic']:
        
        for g, data in retest.groupby('rater'):
            cohen_kappa = compute_cohen_intra(data[feature], rating.loc[data.index, feature])
            
            tmp.append({
                'rater': g,
                'feature': feature,
                'Cohen $\\kappa$': cohen_kappa,
            })

    return pd.DataFrame(tmp).set_index(['rater', 'feature']).groupby('feature')


def _calculate_inter_nominal(rating):
    
    tmp = pd.DataFrame()
    tmp['Fleiss $\\kappa$'] = pd.Series({x:compute_fleiss_kappa(rating, x) for x in NOMINAL_SHORT_MAP.keys()})

    return tmp


def df_counts(mean_rated_df):
    df_counts = mean_rated_df.set_index('gender', append=True).unstack(level=2).video.groupby(level=[0,-1]).count()
    
    df_counts['age_mean'] = mean_rated_df.groupby(['treatment', 'gender']).age.mean()
    df_counts['age_std'] = mean_rated_df.groupby(['treatment', 'gender']).age.std()
    
    return df_counts.round(1)

def reliability_table(rating, retest):

    features = [x for x in VFRATE_SHORT_MAP.keys() if x != "organic_health"]

    rating_data = rating.reset_index()
    test_retest = pd.concat([rating, retest], keys=['test', 'retest'])[features].unstack(level=0)

    icc_df = calculate_icc(rating_data, features)
    icc = icc_df.unstack(level=0).loc[features].dropna(axis=1)

    values = icc['ICC'].map(lambda x: f"{x:0.2f} ") + "" + icc['CI95%'].map(lambda x: f"[{x[0]:0.2f}, {x[1]:0.2f}]")
    icc['side'] = icc.index.map(VFRATE_SIDE_MAP)

    icc = pd.concat([icc['side'], values, icc[['F', 'df1']].droplevel(-1, axis=1).rename(columns={'df1': 'df'})], axis=1)

    tmp = test_retest.groupby('rater').corr('spearman').groupby(level=[1,2]).mean().stack(future_stack=True).stack(future_stack=True)
    icc['Spearman $\\rho$'] = tmp[[(x, 'test', 'retest', x) for x in features]].reset_index(level=[1,2,3], drop=True)

    intra_icc = calculate_intra_icc(test_retest, features, retest)

    icc['intraICC'] = intra_icc.mean()
    icc['intraICC (std)'] = intra_icc.std()

    inter_nominal = _calculate_inter_nominal(rating)
    intra_nominal = _calculate_intra_nominal(rating, retest)
    nominal_table = pd.concat([inter_nominal, intra_nominal.mean(), intra_nominal.std().rename(columns=lambda x: x+' (std)')], axis=1)

    table = pd.concat([icc, nominal_table])

    table['assessed'] = (rating_data[table.index].count() / len(rating_data) * 100).map(lambda x: f"{x:0.1f}%")
    table['n'] = (rating_data.groupby('video').count() == len(rating_data.rater.unique())).sum()

    table = table.rename(index=VFRATE_SHORT_MAP | NOMINAL_SHORT_MAP).rename(index=VFRATE_SYMBOLS_SHORT | NOMINAL_SYMBOLS_MAP).set_index('side', append=True)

    return table.infer_objects().round(2).fillna('-')

def _delta_value_table(paired_rated_df):
    """
    Create an overview table over pre-post delta changes per feature

    Note: At least 6 samples are required, otherwise omited (wilcoxon limit)
    """

    features = [x for x in VFRATE_NAMES_SHORT.keys()]

    prepost_stats = calculate_prepost_stats(paired_rated_df, features)

    keys = list(itertools.product(TREATMENT_TYPE_MAP.keys(), POST_TIMESLOTS + ['avg']))
    # only add to table if sufficiently many samples are present
    counts = paired_rated_df.unstack(level=-1).video.groupby(level=0).count()
    keys = [x for x in keys if x[1] == 'avg' or counts.loc[x[0], x[1]] > 5]

    pvals = prepost_stats.p_val_w.unstack(1).unstack(-1).loc[features, keys]

    delta_mean = prepost_stats.delta.unstack(1).unstack(-1).loc[features, keys].round(1).rename(index=VFRATE_SYMBOLS_SHORT)
    delta_std = prepost_stats.delta_std.unstack(1).unstack(-1).loc[features, keys].round(1).rename(index=VFRATE_SYMBOLS_SHORT)

    delta_table = delta_mean.astype(str) + " ± " + delta_std.astype(str)

    return delta_table, pvals

def _absolute_value_table(mean_rated_df, paired_rated_df):

    features = [x for x in VFRATE_NAMES_SHORT.keys()]

    abs_stats = calculate_absolute_stats(mean_rated_df, paired_rated_df, features)

    pvals = abs_stats.p_value[VFRATE_NAMES_SHORT.keys()].T

    value_mean = abs_stats.value[VFRATE_NAMES_SHORT.keys()].T.round(1).rename(index=VFRATE_SYMBOLS_SHORT)
    value_std = abs_stats.value_std[VFRATE_NAMES_SHORT.keys()].T.round(1).rename(index=VFRATE_SYMBOLS_SHORT)

    value_table = value_mean.astype(str) + " ± " + value_std.astype(str)

    return value_table, pvals

def _concat_tables(value, delta):

    delta2 = delta.xs('avg', level=1, axis=1, drop_level=False).rename(columns={'avg': 'delta'}, level=1)

    common = pd.concat([value, delta2], axis=1)\
        .sort_index(axis=1, level=1, ascending=False, sort_remaining=False)\
        .sort_index(axis=1, level=0, sort_remaining=False)

    return common

def treatment_effect_table(mean_rated_df, only_first=True):
    paired_rated_df = calculate_paired_rated_df(mean_rated_df, only_first)

    value_table, value_pvals = _absolute_value_table(mean_rated_df, paired_rated_df)
    delta_table, delta_pvals = _delta_value_table(paired_rated_df)
    
    table = _concat_tables(value_table, delta_table)
    pvals = _concat_tables(value_pvals, delta_pvals)

    return mark_cells(table, p=pvals)

def feature_assess_correlation_table(mean_rated_df, **kwargs):

    keys_ = ['amplitude_assess', 'wave_assess', 'vibrations_assess', 'phase_closure_assess', 'phasesym_assess', 'periodicity_assess', 'supraglottis_assess']
    rows = {k: VFRATE_SYMBOLS_SHORT.get(k.replace('_assess', ''), 'SG') for k in keys_}

    rho, pval = compute_correlation_and_pval(mean_rated_df.set_index(['video']), rows=rows.keys(), cols=['video_quality'], **kwargs)

    rho = rho.rename(index=rows, columns=VFRATE_SYMBOLS_SHORT)
    pval = pval.rename(index=rows)

    return pd.concat({'was assessed/checked': rho.round(3)})

def parameter_correlation_table(mean_rated_df, gat, only_best=False, **kwargs):

    correlations = parameter_correlations(mean_rated_df, gat, **kwargs)

    correlations = correlations.T.swaplevel(0,1).rename(columns=VFRATE_SYMBOLS_SHORT).sort_index()

    # dropna is required since few parameters are stored as "mean" by GAT but should rather be considered as constant values,
    # for those corr() results in nan 
    tmp = correlations.dropna()

    if only_best:
        tmp = tmp[tmp.index.isin(tmp.abs().idxmax())]

    return tmp.style.apply(color_correlation_cells, axis=None).format(precision=3)