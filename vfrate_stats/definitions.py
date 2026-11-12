VFRATE_NAMES_SHORT = {
    'amplitude': 'Amplitude',
    'wave': 'Mucosal Wave',
    'vibrations': 'Vibrating Tissue',
    'phase_closure': 'Phase Closure Ratio',
    'phasesym': 'Phase Symmetry',
    'periodicity': 'Periodic Regularity',
    'healthy': 'Overall Health Impression',
    'supraglottis_lateral': 'False Vocal Folds',
    'supraglottis_longitudinal': 'Longitudinal Supraglottis',
    'video_quality': 'Video Quality',
}

LOGO_NAMES = {
    'R': 'Roughness',
    'B': 'Breathiness',
    'H': 'Hoarseness',
    'DSI': 'Dysphonia Severity Index',
}

VFRATE_SYMBOLS_SHORT = {
    'amplitude': 'AM',
    'wave': 'MW',
    'vibrations': 'VT',
    'phase_closure': 'CR',
    'phasesym': 'PS',
    'periodicity': 'PR',
    'healthy': 'HI',
    'supraglottis_lateral': 'FV',
    'supraglottis_longitudinal': 'SG',
    'video_quality': 'VQ',
}

VFRATE_SHORT_MAP = {
    'amplitude_left': 'amplitude',
    'amplitude_right': 'amplitude',
    'wave_left': 'wave',
    'wave_right': 'wave',
    'vibrations_left': 'vibrations',
    'vibrations_right': 'vibrations',
    'phase_closure': 'phase_closure',
    'phasesym': 'phasesym',
    'periodicity': 'periodicity',
    'healthy': 'healthy',
    'supraglottis_left': 'supraglottis_lateral',
    'supraglottis_right': 'supraglottis_lateral',
    'supraglottis_anterior': 'supraglottis_longitudinal',
    'supraglottis_posterior': 'supraglottis_longitudinal',
    'video_quality': 'video_quality',
}

VFRATE_SIDE_MAP = {
    'amplitude_left': 'L',
    'amplitude_right': 'R',
    'wave_left': 'L',
    'wave_right': 'R',
    'vibrations_left': 'L',
    'vibrations_right': 'R',
    'supraglottis_left': 'L',
    'supraglottis_right': 'R',
    'supraglottis_anterior': 'A',
    'supraglottis_posterior': 'P',
}

LOGO_SYMBOLS = {
    'R': 'R',
    'B': 'B',
    'H': 'H',
    'DSI': 'DSI',
}


CLOSURE_MAP = {
    'complete': 'complete',
    'anterior': 'medial closure',
    'posterior': 'medial closure',
    'hourglass': 'medial closure',
    'spindle': 'no medial closure',
    'incomplete': 'no medial closure',
    'irregular': 'no medial closure',
}

VERBOSE_ORGANIC = {
    'none': 'None',
    'polyp': 'Polyp',
    'cyste': 'Cyste',
    'reinke_edema': 'Reinke Edema',
    'atrophy': 'Atrophy',
    'paresis': 'Paresis',
    'nodules': 'Nodules',
    'inflamation': 'Inflamation',
    'others': 'Others'
}

VERBOSE_CLOSURE = {
    'complete': 'Complete',
    'anterior': 'Anterior Gap',
    'posterior': 'Posterior Gap',
    'hourglass': 'Hourglass',
    'spindle': 'Spindle Gap',
    'irregular': 'Irregular',
    'incomplete': 'Incomplete'
}

ORGANIC_MAP = {
    'none': 'not present',
    'polyp': 'present',
    'cyste': 'present',
    'reinke_edema': 'present',
    'atrophy': 'present',
    'paresis': 'present',
    'nodules': 'present',
    'inflamation': 'present',
    'others': 'present'
}

NOMINAL_SHORT_MAP = {
    'closure': 'closure',
    'single_organic': 'single_organic'
}

NOMINAL_SYMBOLS_MAP = {
    'closure': 'GC',
    'single_organic': 'OA*'
}

TREATMENT_TYPE_MAP = {
    'medialization': 'Medialization',
    'polyp_removal': 'Polyp removal'
}

POST_TIMESLOTS = ['post_0W', 'post_1W', 'post_4W', 'post_7W', 'post_11W', 'post_22W']

FULL_NAME_MAP = {k:f"{v} ({VFRATE_SYMBOLS_SHORT[k]})" for k,v in VFRATE_NAMES_SHORT.items()}
FULL_NAME_MAP |= {k:f"{v} ({LOGO_SYMBOLS[k]})" for k,v in LOGO_NAMES.items()}

PVALUE_LEVELS = [
    [0.001, '***'],
    [0.01, '**'],
    [0.05, '*'],
    [1, 'ns']
]