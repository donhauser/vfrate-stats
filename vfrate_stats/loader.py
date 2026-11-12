import pandas as pd


from .definitions import FULL_NAME_MAP, VFRATE_SHORT_MAP, TREATMENT_TYPE_MAP

def load_records(filepath):
    return pd.read_excel(filepath, index_col=[0,1,2])

def load_rating(filepath):
    rating = pd.read_excel(filepath, index_col=[0,1])
    
    for g, data in pd.DataFrame(VFRATE_SHORT_MAP.items(), columns=['key', 'target']).reset_index().groupby('target'):
        keys = list(data.key)
        rating[g] = rating[keys].mean(axis=1)

    return rating

def load_gaw_parameters(filepath):
    return pd.read_excel(filepath, index_col=[0], header=[0,1])

def calculate_mean_rating(rating):
    return rating.select_dtypes(include=['number', 'bool']).groupby(level=0).mean()

def calculate_nominal_majority_rating(rating):
    
    # mean health impression against the closure label which most raters agreed on
    closure_map = rating.groupby(level=0).closure.value_counts().groupby(level=0).head(1).index

    # mean health impression against the organic label which most raters agreed on
    organic_map = rating.organic.str.split(';').explode().groupby(level=0).value_counts().groupby(level=0).head(1).index

    return {
        'closure': closure_map,
        'organic': organic_map
    }

def join_mean_rated_df(records, mean_rating):
    return records.join(mean_rating, on='video', how='inner')

def revert_object_dtypes(mean_rated_df, rating):
    KEYS = [x for x in rating.keys() if not '_assess' in x and x != 'supraglottis'] + ['R', 'B', 'H']
    
    for key in KEYS: # revert object dtypes
        try:
            mean_rated_df[key] = mean_rated_df[key].astype(float)
        except:
            pass
    
    return mean_rated_df

def calculate_paired_rated_df(mean_rated_df, only_first=True):
    # restrict to pre and the first post recording

    paired_rated_df = mean_rated_df.groupby(level=[0,1], sort=False).head(2)

    if only_first:
        paired_rated_df = paired_rated_df.reset_index(-1)
        paired_rated_df['prepost'] = paired_rated_df['post_category'].str.replace(r'_(.*)', '', regex=True)
        paired_rated_df = paired_rated_df.groupby(['subject', 'prepost']).head(1).reset_index(-1).set_index(['oid', 'post_category'], append=True)
    
    return paired_rated_df

def calculate_unpaired_comparison_df(paired_rated_df):
    treatment_keys = list(TREATMENT_TYPE_MAP.keys())

    df = paired_rated_df.loc[treatment_keys].reset_index()
    df['prepost'] = df['post_category'].str.replace(r'_(.*)', '', regex=True)

    tmp = paired_rated_df.loc['control'].copy().reset_index()
    tmp['prepost'] = 'control' 

    result_dfs = [df]

    for key in treatment_keys:
        tmp_copy = tmp.copy()
        tmp_copy['treatment'] = key

        result_dfs.append(tmp_copy)

    return pd.concat(result_dfs)

def create_combined(mean_rated_df, gat, group=None):
    names = FULL_NAME_MAP

    mean_rating = mean_rated_df.set_index('video')[list(names.keys())+([group] if group is not None else [])]

    return pd.concat({'rating': mean_rating}, axis=1).join(gat, how='inner')
