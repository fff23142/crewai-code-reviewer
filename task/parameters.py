import math


def next_prime(x):
    """Return the smallest prime >= x."""
    if x <= 2:
        return 2
    p = x | 1  # odd
    while not _is_prime(p):
        p += 2
    return p


def _is_prime(n):
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0 or n % 3 == 0:
        return False
    i = 5
    while i * i <= n:
        if n % i == 0 or n % (i + 2) == 0:
            return False
        i += 6
    return True


def params_for(n, B, sigma_enc=0.0):
    """Derive all scheme parameters from (n, B).

    Formula: q = next_prime(max(2 * m**2 * B, 65537))
        where m = 2 * n * k_initial, k_initial = ceil(log2(65537)) = 17

    After q is chosen, k is recomputed as ceil(log2(q)).
    """
    k_init = 17  # ceil(log2(65537))
    m_val = 2 * n * k_init
    q_candidate = max(2 * m_val * m_val * B, 65537)
    q_val = next_prime(q_candidate)
    k_val = math.ceil(math.log2(q_val))
    # Re-derive m with actual k
    m_val = 2 * n * k_val
    w_g = n * k_val
    omega_val = n * k_val
    ell_val = k_val * (B + 1)
    sigma0 = 1.0
    sigma = 1.0
    tau = sigma * math.sqrt(m_val)
    return {
        'n': n, 'B': B, 'k': k_val, 'q': q_val,
        'm': m_val, 'w_g': w_g, 'omega': omega_val, 'ell': ell_val,
        'sigma0': sigma0, 'sigma': sigma, 'sigma_enc': sigma_enc,
        'tau': tau,
    }


# Default toy parameters (used when nothing overridden)
n = 2
B = 1
_defaults = params_for(n, B)
k = _defaults['k']
q = _defaults['q']
m = _defaults['m']
w_g = _defaults['w_g']
omega = _defaults['omega']
ell = _defaults['ell']
sigma0 = _defaults['sigma0']
sigma = _defaults['sigma']
sigma_enc = _defaults['sigma_enc']
tau = _defaults['tau']


def apply(params_dict):
    """Apply a parameter dict to module-level globals (used by test scripts)."""
    import sys
    mod = sys.modules[__name__]
    for key in ['n', 'B', 'k', 'q', 'm', 'w_g', 'omega', 'ell',
                'sigma0', 'sigma', 'sigma_enc', 'tau']:
        if key in params_dict:
            setattr(mod, key, params_dict[key])


__all__ = ['n', 'B', 'k', 'q', 'm', 'w_g', 'omega', 'sigma0', 'sigma',
           'sigma_enc', 'tau', 'ell', 'params_for', 'apply']
