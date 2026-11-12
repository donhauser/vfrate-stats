import pandas as pd
import pingouin as pg
import numpy as np
from scipy import stats
import warnings

from statsmodels.stats.inter_rater import fleiss_kappa, cohens_kappa
from statsmodels.stats import inter_rater as irr

from scipy.stats import mannwhitneyu

from vfrate_stats.loader import create_combined

from .definitions import POST_TIMESLOTS, TREATMENT_TYPE_MAP


def calculate_icc(rating_data, features):
    icc_df = {}
    
    for key in features:
        try:
            icc = pg.intraclass_corr(data=rating_data, targets='video', raters='rater', ratings=key, nan_policy='omit')
            
            for i in [1, 4, 5]:
                icc_type = icc.iloc[i].Type
                tmp = icc.iloc[i]
                
                icc_df[(icc_type, key)] = tmp[['ICC', 'CI95%']]
            
            icc_df[('', key)] = icc.iloc[1][['F', 'df1']]
        except ImportError:
            print("> pass")
    
    return pd.DataFrame(icc_df).T

def calculate_intra_icc(test_retest, features, retest):
    intra_icc = pd.DataFrame()
    
    stacked_rt = test_retest.loc[retest.index].stack(level=-1, future_stack=True).reset_index()
    
    for key in features:
        icc_per_rater = {}
        
        for rater_id, df_rater in stacked_rt.groupby("rater"):
            
            with np.errstate(invalid='ignore', divide='ignore'):
                icc = pg.intraclass_corr(
                    data=df_rater,
                    targets='video',
                    raters='level_2',
                    ratings=key,
                    nan_policy='omit'
                )
            
            icc_value = icc.loc[icc['Type'] == 'ICC2', 'ICC'].values[0]
            icc_per_rater[rater_id] = float(icc_value)
        
        intra_icc[key] = icc_per_rater
    
    return intra_icc

def compute_fleiss_kappa(df, column):
    df = df.reset_index(-1)
    
    tmp = df[df.index.duplicated(keep=False)].set_index('rater',append=True)[column].unstack(-1)
    
    # create a np array with numerical values for each category
    arr = np.unique(tmp.dropna().to_numpy(), return_inverse=True)[1].reshape(-1, len(tmp.keys()))
    
    return float(fleiss_kappa(irr.aggregate_raters(arr)[0], method='fleiss'))

def compute_cohen_intra(test, retest):
    # Create the crosstab (confusion matrix)
    confusion = pd.crosstab(test, retest)
    
    idx = confusion.index.union(confusion.columns)
    confusion = confusion.reindex(index=idx, columns=idx, fill_value=0)
    
    kappa_res = cohens_kappa(confusion)

    return kappa_res.kappa

def subsample_corr(df, group, n=100, method='spearman'):
    
    res = []

    for i in range(n):
        # limit to one random row per group
        tmp = df.groupby(group).sample(1, random_state=i)
        del tmp[group]
        tmp = tmp.corr(method)

        res.append(tmp)

    res = pd.concat(res)
    levels = list(range(res.index.nlevels))
    
    return res.groupby(level=levels, sort=False).mean()


def get_corr_pval_func(method):
    match method:
        case "pearson":
            return lambda x, y: stats.pearsonr(x, y)[1]
        case "spearman":
            return lambda x, y: stats.spearmanr(x, y)[1]
        case _:
            raise ValueError(f"Unknown method {method}")

def _compute_correlation(df, keys, group, n, method):
    keys = list(keys)

    if group is None:
        rho = df[keys].corr(method)
    else:
        keys.append(group)
        rho = subsample_corr(df[keys], group, n=n, method=method)
    return rho

def _compute_pval(df, keys, group, n, method):
    keys = list(keys)

    pval_func = get_corr_pval_func(method)
    if group is None:
        pval = df[keys].corr(method=pval_func) - np.eye(len(keys))
    else:
        keys.append(group)
        pval = subsample_corr(df[keys], group, n=n, method=pval_func) - np.eye(len(keys) -1)
    return pval

def compute_correlation_and_pval(df, group=None, rows=None, cols=None, n=100, method='spearman'):
    if rows is None:
        rows = list(df.index)
    if cols is None:
        cols = rows

    keys = list(set(rows) | set(cols))
    
    rho = _compute_correlation(df, keys, group, n, method)
    pval = _compute_pval(df, keys, group, n, method)

    rho = rho.loc[rows, cols]
    pval = pval.loc[rows, cols]

    return rho, pval

def parameter_correlations(mean_rated_df, gat, group=None, n=100, method='spearman'):
    combined = create_combined(mean_rated_df, gat, group)

    if group is None:
        rho = combined.corr(method)
    else:
        group2 = ('rating', group)
        rho = subsample_corr(combined, group2, method=method, n=n)

    keys = [x for x in combined[['rating']].keys() if x[1] != group]
    
    return rho.loc[keys, gat.keys()].loc['rating']

def get_top1_parameters(rho):
    return rho.abs().T.idxmax().unique()

def calculate_prepost_stats(paired_rated_df, features):
    results = []
    
    for treatment in TREATMENT_TYPE_MAP.keys():
        for feature in features:
            for post_time in POST_TIMESLOTS:
                unstacked = paired_rated_df.loc[treatment].unstack()
                
                unstacked = unstacked[unstacked[feature][post_time].notnull()]
                
                pre = unstacked[feature].pre
                post = unstacked[feature][post_time]
                delta = post - pre
                
                with warnings.catch_warnings():
                    warnings.filterwarnings("ignore", category=RuntimeWarning)
                    # test for normality
                    _, shapiro_p = stats.shapiro(delta)
                
                    t_stat, p_val_t = stats.ttest_rel(post, pre, nan_policy="omit")
                    w_stat, p_val_w = stats.wilcoxon(post, pre)
                
                # If not normal distributed set to nan
                if shapiro_p <= 0.05:
                    t_stat, p_val_t = np.nan, np.nan
                
                results.append({
                    'treatment': treatment,
                    'post_time': post_time,
                    "feature": feature,
                    "shapiro_p": shapiro_p,
                    "t_stat": t_stat,
                    "p_val_t": p_val_t,
                    "w_stat": w_stat,
                    "p_val_w": p_val_w,
                    "delta": float(delta.mean()),
                    "delta_std": float(delta.std())
                })
            
            unstacked = paired_rated_df.loc[treatment].unstack()
            
            pre = unstacked[feature].pre
            post = unstacked[feature][POST_TIMESLOTS].mean(axis=1)
            
            delta = post - pre
            
            _, shapiro_p = stats.shapiro(delta)
            
            t_stat, p_val_t = stats.ttest_rel(post, pre, nan_policy="omit")
            w_stat, p_val_w = stats.wilcoxon(post, pre)
            
            # not normal -> set to nan
            if shapiro_p <= 0.05:
                t_stat, p_val_t = np.nan, np.nan
            
            results.append({
                'treatment': treatment,
                'post_time': 'avg',
                "feature": feature,
                "shapiro_p": shapiro_p,
                "t_stat": t_stat,
                "p_val_t": p_val_t,
                "w_stat": w_stat,
                "p_val_w": p_val_w,
                "delta": float(delta.mean()),
                "delta_std": float(delta.std())
            })
    
    return pd.DataFrame(results).set_index(["feature", 'treatment', 'post_time'])

def calculate_absolute_stats(mean_rated_df, paired_rated_df, features):
    results = []
    
    for feature in features:
        for treatment in ['medialization', 'polyp_removal']:
            for prepost in ['pre', 'post']:
                
                if prepost == 'pre':
                    
                    unstacked = paired_rated_df.loc[treatment].unstack()[feature]
                    
                    stat, p = mannwhitneyu(unstacked['pre'], mean_rated_df.loc['control'].unstack()[feature].pre, alternative='two-sided')
                    value = unstacked['pre'].mean()
                    value_std = unstacked['pre'].std()
                else:
                    post = unstacked[['post_0W', 'post_1W', 'post_4W', 'post_7W', 'post_11W', 'post_22W']].stack()
                    
                    stat, p = mannwhitneyu(post, paired_rated_df.loc['control'].unstack()[feature].pre, alternative='two-sided')
                    value = post.mean()
                    value_std = post.std()
                
                results.append({
                    'col': feature,
                    'col1': treatment, # name
                    'col2': prepost, # pre or post
                    'U_statistic': stat,
                    'p_value': p,
                    'value': value,
                    'value_std': value_std
                })
        
        results.append({
            'col': feature,
            'col1': 'control',
            'col2': "",
            'value': paired_rated_df.loc['control'][feature].mean(),
            'value_std': paired_rated_df.loc['control'][feature].std()
        })
    
    return pd.DataFrame(results).set_index(['col', 'col1', 'col2']).unstack(0)
