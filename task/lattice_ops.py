import random
import math
import numpy as np
from .parameters import n, m, q, k, sigma0, sigma, w_g


class SeededMatrix:
    """Random matrix backed by a seed, materialized on demand via __array__."""

    def __init__(self, seed, shape, low, high, modulus):
        self._seed = seed
        self._shape = shape
        self._low = low
        self._high = high
        self._modulus = modulus
        self._data = None

    def _materialize(self):
        if self._data is None:
            rng = np.random.RandomState(self._seed)
            self._data = rng.randint(self._low, self._high, self._shape, dtype=np.int64) % self._modulus
        return self._data

    def __array__(self, dtype=None, copy=None):
        arr = self._materialize()
        if dtype is not None:
            return arr.astype(dtype)
        if copy is False:
            return arr
        return arr.copy()

    def __add__(self, other):
        return self._materialize() + other

    def __radd__(self, other):
        return other + self._materialize()

    def __mul__(self, other):
        return self._materialize() * other

    def __rmul__(self, other):
        return other * self._materialize()

    def __sub__(self, other):
        return self._materialize() - other

    def __rsub__(self, other):
        return other - self._materialize()

    def __matmul__(self, other):
        return self._materialize() @ other

    def __rmatmul__(self, other):
        return other @ self._materialize()

    def __mod__(self, other):
        return self._materialize() % other

    def materialize_col_slice(self, col_start, col_end):
        """Return self[:, col_start:col_end] without storing the full matrix."""
        rows, _ = self._shape
        width = col_end - col_start
        if width <= 0:
            raise ValueError(f"invalid slice: [{col_start}:{col_end}]")
        result = np.zeros((rows, width), dtype=np.int64)
        rng = np.random.RandomState(self._seed)
        for i in range(rows):
            full_row = rng.randint(self._low, self._high,
                                   self._shape[1], dtype=np.int64) % self._modulus
            result[i, :] = full_row[col_start:col_end]
        return result

    def materialize_row_slice(self, row_start, row_end):
        """Return self[row_start:row_end, :] without storing the full matrix."""
        if row_start < 0 or row_end > self._shape[0] or row_start >= row_end:
            raise ValueError(f"invalid row slice: [{row_start}:{row_end}]")
        rng = np.random.RandomState(self._seed)
        # Skip rows before row_start
        for _ in range(row_start):
            rng.randint(self._low, self._high, self._shape[1], dtype=np.int64)
        # Generate the requested rows
        n_rows = row_end - row_start
        result = np.zeros((n_rows, self._shape[1]), dtype=np.int64)
        for i in range(n_rows):
            result[i, :] = rng.randint(self._low, self._high,
                                       self._shape[1], dtype=np.int64) % self._modulus
        return result

    @property
    def shape(self):
        return self._shape


def generate_gadget_matrix():
    G = np.zeros((n, m), dtype=np.int64)
    for i in range(n):
        for j in range(k):
            G[i, i * k + j] = (1 << j) % q
    return G


def generate_gadget_prod():
    wg = n * k
    Gp = np.zeros((n, wg), dtype=np.int64)
    for i in range(n):
        for j in range(k):
            Gp[i, i * k + j] = (1 << j) % q
    return Gp


def g_inv_vector(v):
    result = np.zeros(w_g, dtype=np.int64)
    for i, val in enumerate(v):
        x = int(val) % q
        for j in range(k):
            result[i * k + j] = (x >> j) & 1
    return result


def g_inv_matrix(A):
    A_np = np.array(A, dtype=np.int64)
    n_rows, t = A_np.shape
    result = np.zeros((w_g, t), dtype=np.int64)
    for j in range(k):
        result[j::k, :] = (A_np >> j) & 1
    return result


def sample_discrete_gaussian(sigma_val):
    """Sample from discrete Gaussian D_{Z, σ²} (statistical convention).

    P(x) ∝ exp(-x² / (2·σ²)),  x ∈ Z

    Uses rejection sampling with uniform proposal over [-tail, tail]
    where tail = ceil(13·σ), giving statistical error < 2^{-128}.
    """
    if sigma_val < 1e-12:
        return 0

    tail = max(1, int(13.0 * sigma_val + 0.5))
    two_sigma_sq = 2.0 * sigma_val * sigma_val

    while True:
        x = random.randint(-tail, tail)
        rho = math.exp(-float(x * x) / two_sigma_sq)
        if random.random() <= rho:
            return x


def sample_gaussian(sigma_val, size):
    """Sample `size` i.i.d. discrete Gaussians D_{Z, σ²}."""
    if sigma_val < 1e-12:
        return np.zeros(size, dtype=np.int64)

    result = np.zeros(size, dtype=np.int64)
    tail = max(1, int(13.0 * sigma_val + 0.5))
    two_sigma_sq = 2.0 * sigma_val * sigma_val

    for i in range(size):
        while True:
            x = random.randint(-tail, tail)
            rho = math.exp(-float(x * x) / two_sigma_sq)
            if random.random() <= rho:
                result[i] = x
                break
    return result


def trap_gen():
    m_bar = m - w_g
    if m_bar <= 0:
        raise ValueError(f"m={m} too small, need m > w_g={w_g}")

    Gp = generate_gadget_prod()
    A_bar = np.random.randint(0, q, (n, m_bar), dtype=np.int64)

    R = np.zeros((m_bar, w_g), dtype=np.int64)
    for i in range(m_bar):
        for j in range(w_g):
            R[i, j] = sample_discrete_gaussian(sigma0)

    Gp_minus_AR = (Gp - A_bar @ R) % q
    A = np.hstack([A_bar, Gp_minus_AR]).astype(np.int64)
    T = np.vstack([R, np.eye(w_g, dtype=np.int64)]).astype(np.int64)

    return A, T


def sample_pre(A, T_A, U_target):
    A_np = np.array(A, dtype=np.int64)
    T_np = np.array(T_A, dtype=np.int64)
    U_np = np.array(U_target, dtype=np.int64)

    if U_np.ndim == 1:
        U_np = U_np.reshape(-1, 1)

    m_A = A_np.shape[1]
    if T_np.shape[0] != m_A:
        R = T_np
        I_w = np.eye(w_g, dtype=np.int64)
        T_np = np.vstack([R[:m_A - w_g], I_w])

    _, t = U_np.shape
    E = np.zeros((m_A, t), dtype=np.int64)
    for col in range(t):
        u = U_np[:, col]

        p = np.array([sample_discrete_gaussian(sigma) for _ in range(m_A)], dtype=np.int64)
        w = (u - A_np @ p) % q
        z = np.array(g_inv_vector(w), dtype=np.int64)
        e = (p + T_np @ z) % q
        E[:, col] = e

    return E


def g_inv_matrix_wide(U_target, gadget_width):
    U_np = np.array(U_target, dtype=np.int64)
    n_rows, t = U_np.shape

    result = np.zeros((gadget_width, t), dtype=np.int64)
    num_blocks = gadget_width // w_g

    for b in range(num_blocks):
        block_start = b * n_rows
        block_end = block_start + n_rows
        if block_start >= n_rows:
            break
        U_block = U_np[:min(n_rows, block_end - block_start)]
        result[b * w_g: (b + 1) * w_g, :] = g_inv_matrix(U_block)[:w_g, :t]

    return result


def extend_right(A, T_A, B):
    """ExtendRight(A, T_A, B) -> T_{[A|B]}

    A: n x m_A, T_A: m_A x w_g, B: n x w_g
    A@T_A = G_prod (n x w_g)

    采样 R 使得 A@R = G_prod - B, 返回 T = [R; I_{w_g}] ∈ Z^{(m_A+w_g) x w_g}
    满足 [A|B] @ T = A@R + B = G_prod
    """
    A_np = np.array(A, dtype=np.int64)
    B_np = np.array(B, dtype=np.int64)
    if B_np.ndim == 1:
        B_np = B_np.reshape(-1, 1)

    Gp = generate_gadget_prod()
    m_B = B_np.shape[1]

    cols = []
    for j in range(m_B):
        delta = (Gp[:, j:j+1] - B_np[:, j:j+1]) % q
        r = sample_pre(A, T_A, delta)
        cols.append(r)
    R = np.hstack(cols)

    I_w = np.eye(m_B, dtype=np.int64)
    return np.vstack([R, I_w]) % q


def extend_left(A_new, B, T_B):
    """ExtendLeft: 给定 B 的陷门 T_B (B@T_B = G_prod),
    构造 [A_new | B] 的陷门.

    A_new: n x m_new (新增的左半部分)
    B:     n x m_B   (已有陷门的矩阵)
    T_B:   m_B x w_g (B 的陷门)

    返回 T = [0_{m_new x w_g}; T_B] ∈ Z^{(m_new+m_B) x w_g}
    验证: [A_new | B] @ T = A_new·0 + B·T_B = G_prod
    """
    A_np = np.array(A_new, dtype=np.int64)
    T_np = np.array(T_B, dtype=np.int64)

    m_new = A_np.shape[1]
    w_g = T_np.shape[1]

    top = np.zeros((m_new, w_g), dtype=np.int64)
    return np.vstack([top, T_np]) % q


def matrix_vector_mult(A, x):
    A_np = np.array(A, dtype=np.int64)
    x_np = np.array(x, dtype=np.int64)
    return (A_np @ x_np) % q


def matrix_multiply(A, B, mod_q=None):
    if mod_q is None:
        mod_q = q
    A_np = np.array(A, dtype=np.int64)
    B_np = np.array(B, dtype=np.int64)
    return (A_np @ B_np) % mod_q


def dot_product(a, b):
    a_np = np.array(a, dtype=np.int64)
    b_np = np.array(b, dtype=np.int64)
    return int(np.dot(a_np, b_np) % q)


def matrix_add(A, B):
    return (np.array(A, dtype=np.int64) + np.array(B, dtype=np.int64)) % q


def matrix_scalar_mult(A, scalar):
    return (np.array(A, dtype=np.int64) * scalar) % q


def identity_matrix(dim):
    return np.eye(dim, dtype=np.int64)


def matrix_transpose(A):
    return np.array(A, dtype=np.int64).T


def kronecker_product(A, B):
    return np.kron(np.array(A, dtype=np.int64), np.array(B, dtype=np.int64)) % q
