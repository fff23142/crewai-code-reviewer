import warnings
import numpy as np
from .parameters import n, m, q, ell, k, omega
from .lattice_ops import trap_gen, generate_gadget_prod, g_inv_matrix, SeededMatrix


class MatrixCommitment:
    def __init__(self):
        self.omega = omega

        B_arr, T_B_arr = trap_gen()
        self.B = B_arr
        self.T_B = T_B_arr
        self.G = generate_gadget_prod()

        self.W = SeededMatrix(0x57A1, (ell * n, self.omega), -3, 4, q)
        self.V = SeededMatrix(0x7B2E, (self.omega, ell * self.omega), -3, 4, q)

        self._V_full = None
        self._W_full = None
        self._wv = None
        self._tb_blocks = {}
        self._tb_kron_cache = {}

    def _get_V_full(self):
        if self._V_full is None:
            self._V_full = np.array(self.V)
        return self._V_full

    def _get_W_full(self):
        if self._W_full is None:
            self._W_full = np.array(self.W)
        return self._W_full

    def _get_wv(self):
        if self._wv is None:
            self._wv = (self._get_W_full() @ self._get_V_full()) % q
        return self._wv

    def _get_t_overline_block(self, i):
        if i not in self._tb_blocks:
            V_full = self._get_V_full()
            W_block = self._get_W_full()[i * n:(i + 1) * n, :]
            X_block = (W_block @ V_full) % q
            wv_cols = X_block.shape[1]
            G_block = g_inv_matrix(X_block)

            I_block = np.zeros((self.omega, wv_cols), dtype=np.int64)
            I_block[:, i * self.omega: (i + 1) * self.omega] = np.eye(self.omega, dtype=np.int64)

            A_block = (I_block - G_block) % q
            self._tb_blocks[i] = (self.T_B @ A_block) % q
        return self._tb_blocks[i]

    def commit(self, x):
        x_arr = np.array(x, dtype=np.int64).flatten()[:ell]
        W_full = self._get_W_full()
        C_x = np.zeros((n, self.omega), dtype=np.int64)
        for i, xi in enumerate(x_arr):
            xi = int(xi)
            if xi == 0:
                continue
            W_block = W_full[i * n:(i + 1) * n, :]
            C_x = (C_x + xi * W_block) % q
        return C_x

    def open(self, x):
        x_arr = np.array(x, dtype=np.int64).flatten()[:ell]
        Z_x = None
        for i, xi in enumerate(x_arr):
            if xi != 0:
                block = self._get_t_overline_block(i)
                term = (int(xi) * block) % q
                Z_x = term.copy() if Z_x is None else (Z_x + term) % q
        if Z_x is None:
            warnings.warn("open() called with all-zero x vector — "
                          "returning zero matrix. This may indicate a bug.",
                          RuntimeWarning, stacklevel=2)
            return np.zeros((m, ell * self.omega), dtype=np.int64)
        return Z_x

    def ver(self):
        return self._get_V_full()

    def _apply_V_kron_y(self, y_arr):
        """V @ (y ⊗ I_ω) → ω×ω, vectorized over ℓ blocks of cached V.

        V has shape (ω, ℓω). Each block V_i = V[:, i·ω:(i+1)·ω] is ω×ω.
        V @ (y ⊗ I_ω) = Σ y_i · V_i.
        """
        V_full = self._get_V_full()
        result = np.zeros((self.omega, self.omega), dtype=np.int64)
        for i, yi in enumerate(y_arr):
            yi = int(yi)
            if yi == 0:
                continue
            cs = i * self.omega
            ce = cs + self.omega
            result = (result + yi * V_full[:, cs:ce]) % q
        return result

    def _apply_c0_Zx_kron_y(self, c0, x_arr, y_arr):
        """Lazy: c0 @ Z_x @ (y ⊗ I_ω) → 1×ω.

        Computes WV row-blocks on-the-fly from W seed + cached V,
        avoiding full WV materialisation.
        """
        c0_arr = np.array(c0, dtype=np.int64).flatten()
        result = np.zeros(self.omega, dtype=np.int64)
        V_full = self._get_V_full()
        y_hash = hash(y_arr.tobytes())

        for i, xi in enumerate(x_arr):
            xi = int(xi)
            if xi == 0:
                continue
            cache_key = (i, y_hash)
            if cache_key in self._tb_kron_cache:
                tb_y = self._tb_kron_cache[cache_key]
            else:
                W_block = self._get_W_full()[i * n:(i + 1) * n, :]
                WV_block_row = (W_block @ V_full) % q
                tb_y = np.zeros((self.T_B.shape[0], self.omega), dtype=np.int64)
                for j, yj in enumerate(y_arr):
                    yj = int(yj)
                    if yj == 0:
                        continue
                    cs = j * self.omega
                    ce = cs + self.omega
                    wv_sub = WV_block_row[:, cs:ce]
                    G_j = g_inv_matrix(wv_sub)
                    if i == j:
                        A_j = (np.eye(self.omega, dtype=np.int64) - G_j) % q
                    else:
                        A_j = (-G_j) % q
                    tb_y = (tb_y + yj * (self.T_B @ A_j)) % q
                self._tb_kron_cache[cache_key] = tb_y
            result = (result + xi * (c0_arr @ tb_y)) % q
        return result

    def verify(self, C_x, Z_x, x, V=None):
        if V is None:
            V = self._get_V_full()

        x_arr = np.array(x, dtype=np.int64).flatten()[:ell]
        Cx = np.array(C_x, dtype=np.int64)
        Zx = np.array(Z_x, dtype=np.int64)

        CV = (Cx @ V) % q
        BZ = (self.B @ Zx) % q
        x_kron_G = np.kron(x_arr.reshape(1, -1), self.G)

        left = (CV + BZ) % q
        expected = x_kron_G % q
        return np.array_equal(left, expected)


def gen_coeff(S):
    coeffs = _compute_polynomial(S)
    B_size = len(S)

    while len(coeffs) < B_size + 1:
        coeffs.append(0)

    y = []
    for yi in coeffs[:B_size + 1]:
        val = yi % q
        for j in range(k):
            y.append((val >> j) & 1)

    return np.array(y, dtype=np.int64)


def _compute_polynomial(S):
    coeffs = [1]

    for id_val in S:
        if isinstance(id_val, str):
            import hashlib
            h = hashlib.sha256(id_val.encode()).hexdigest()
            id_val = int(h, 16) % q

        id_val = id_val % q
        new_coeffs = [0] * (len(coeffs) + 1)
        for i, c in enumerate(coeffs):
            new_coeffs[i] = (new_coeffs[i] - c * id_val) % q
            new_coeffs[i + 1] = (new_coeffs[i + 1] + c) % q
        coeffs = new_coeffs

    return coeffs


def construct_ID_vector(id_val, B_size):
    if isinstance(id_val, str):
        import hashlib
        h = hashlib.sha256(id_val.encode()).hexdigest()
        id_val = int(h, 16) % q

    id_val = id_val % q
    ID_vec = []
    power = 1
    for _ in range(B_size + 1):
        for j in range(k):
            ID_vec.append((power * (1 << j)) % q)
        power = (power * id_val) % q

    return np.array(ID_vec, dtype=np.int64)
