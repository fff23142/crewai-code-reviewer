import numpy as np
from .parameters import n, m, q, ell, omega, sigma, sigma_enc
from .lattice_ops import sample_pre, sample_gaussian, extend_right, SeededMatrix
from .matrix_commitment import MatrixCommitment


class DecomposableIPE:
    def __init__(self, vector_length=None):
        if vector_length is None:
            vector_length = ell
        self.ell = vector_length
        self.omega = omega
        self.mc = MatrixCommitment()

        self.B = None
        self.T_B = None
        self.B1 = None
        self.B2 = None
        self.B3 = None
        self.P = None

    def setup(self):
        self.B = self.mc.B
        self.T_B = self.mc.T_B

        self.B1 = SeededMatrix(0x3C91, (n, self.omega), -3, 4, q)
        self.B2 = SeededMatrix(0x4DA2, (n, self.omega), -3, 4, q)
        self.B3 = SeededMatrix(0x5EB3, (n, self.omega), -3, 4, q)
        self.P = SeededMatrix(0x6FC4, (n,), 0, q, q)

        mpk = {
            'mc': self.mc,
            'B': self.B,
            'B1': self.B1,
            'B2': self.B2,
            'B3': self.B3,
            'P': self.P
        }
        msk = self.T_B

        return mpk, msk

    def vector_specific(self, y):
        y_arr = np.array(y, dtype=np.int64).flatten()[:self.ell]
        V_y = self.mc._apply_V_kron_y(y_arr)
        B1_mat = np.array(self.B1)
        dig_S = (-(B1_mat @ V_y)) % q
        return dig_S

    def key_specific(self, dig_S, t):
        t_mod = t % q
        B2_tB3 = (self.B2 + t_mod * self.B3) % q

        T1 = extend_right(self.B, self.T_B, dig_S)
        F1 = np.hstack([self.B, dig_S])
        T2 = extend_right(F1, T1, B2_tB3)
        F_full = np.hstack([F1, B2_tB3])

        k_full = sample_pre(F_full, T2, self.P).flatten()
        k1 = k_full[:m] % q
        k2 = k_full[m:m + self.omega] % q
        k3 = k_full[m + self.omega:] % q

        sk = np.hstack([k1, k2, k3])
        return sk

    def encrypt(self, x, m_msg, t):
        s = np.random.randint(0, q, n, dtype=np.int64)

        e0 = sample_gaussian(sigma_enc, m)
        e1 = sample_gaussian(sigma_enc, self.omega)
        e2 = sample_gaussian(sigma_enc, self.omega)
        e3_val = sample_gaussian(sigma_enc, 1)[0]

        C_x = self.mc.commit(x)

        c0 = (s @ self.B + e0) % q

        B1_Cx = (self.B1 + C_x) % q
        c1 = (s @ B1_Cx + e1) % q

        t_mod = t % q
        B2_tB3 = (self.B2 + t_mod * self.B3) % q
        c2 = (s @ B2_tB3 + e2) % q

        c3 = (int(s @ self.P) + m_msg * (q // 2) + e3_val) % q

        return (c0, c1, c2, c3)

    def encrypt_with_commitment(self, C_x, t, m_msg):
        """Online fast-path: encrypt using pre-computed commitment C_x."""
        s = np.random.randint(0, q, n, dtype=np.int64)

        e0 = sample_gaussian(sigma_enc, m)
        e1 = sample_gaussian(sigma_enc, self.omega)
        e2 = sample_gaussian(sigma_enc, self.omega)
        e3_val = sample_gaussian(sigma_enc, 1)[0]

        c0 = (s @ self.B + e0) % q

        B1_Cx = (self.B1 + C_x) % q
        c1 = (s @ B1_Cx + e1) % q

        t_mod = t % q
        B2_tB3 = (self.B2 + t_mod * self.B3) % q
        c2 = (s @ B2_tB3 + e2) % q

        c3 = (int(s @ self.P) + m_msg * (q // 2) + e3_val) % q

        return (c0, c1, c2, c3)

    def decrypt(self, sk, ct, y, x, t):
        c0, c1, c2, c3 = ct
        y_arr = np.array(y, dtype=np.int64).flatten()[:self.ell]
        x_arr = np.array(x, dtype=np.int64).flatten()[:self.ell]

        dot_xy = int(np.dot(x_arr, y_arr) % q)
        if dot_xy != 0:
            return None

        V_y = self.mc._apply_V_kron_y(y_arr)
        c1_V_y = (c1 @ V_y) % q
        c0_Zx_y = self.mc._apply_c0_Zx_kron_y(c0, x_arr, y_arr)
        c4 = (-c1_V_y - c0_Zx_y) % q

        c_all = np.hstack([c0, c4, c2])

        product = int(c_all @ sk) % q
        diff = (c3 - product) % q

        if diff > q // 2:
            if abs(diff - q // 2) < abs(q - diff):
                return 1
            else:
                return 0
        else:
            if abs(diff - q // 2) < diff:
                return 1
            else:
                return 0
