from .parameters import n, B, ell
from .decomposable_ipe import DecomposableIPE
from .matrix_commitment import gen_coeff, construct_ID_vector


class BatchIBE:
    def __init__(self, sec_param=None, batch_size=None):
        self.n = sec_param if sec_param is not None else n
        self.B = batch_size if batch_size is not None else B
        self.l = ell
        self.ipe = DecomposableIPE(self.l)

    # ---- Standard (non-cached) API ----

    def setup(self):
        mpk_ipe, msk_ipe = self.ipe.setup()
        mpk = {
            'mc': mpk_ipe['mc'],
            'B': mpk_ipe['B'],
            'B1': mpk_ipe['B1'],
            'B2': mpk_ipe['B2'],
            'B3': mpk_ipe['B3'],
            'P': mpk_ipe['P']
        }
        return mpk, msk_ipe

    def digest(self, S):
        y = gen_coeff(S)
        dig = self.ipe.vector_specific(y)
        return dig, y

    def keygen(self, msk, dig, t):
        sk = self.ipe.key_specific(dig, t)
        return sk

    def encrypt(self, mpk, id_val, t, m_msg):
        x = construct_ID_vector(id_val, self.B)
        ct = self.ipe.encrypt(x, m_msg, t)
        return ct

    def decrypt(self, sk, ct, S, id_val, t):
        x = construct_ID_vector(id_val, self.B)
        y = gen_coeff(S)
        return self.ipe.decrypt(sk, ct, y, x, t)

    # ---- Offline pre-computation ----

    def precompute_identity(self, mpk, id_str):
        """Offline: compute and cache commitment for a single identity."""
        from . import redis_cache as rc
        x = construct_ID_vector(id_str, self.B)
        C_x = mpk['mc'].commit(x)
        rc.cache_commitment(id_str, self.B, C_x)
        return C_x

    def precompute_digest(self, S):
        """Offline: compute and cache digest for an identity set."""
        from . import redis_cache as rc
        y = gen_coeff(S)
        dig = self.ipe.vector_specific(y)
        rc.cache_digest(S, dig, y)
        return dig, y

    def precompute_batch(self, mpk, identities, S):
        """Offline: pre-compute commitments for all ids + digest for S."""
        for id_str in identities:
            self.precompute_identity(mpk, id_str)
        self.precompute_digest(S)

    # ---- Online fast-path ----

    def encrypt_online(self, mpk, id_val, t, m_msg):
        """Online: encrypt using cached commitment (fast-path)."""
        from . import redis_cache as rc
        C_x = rc.get_commitment(str(id_val), self.B)
        if C_x is not None:
            # Use cached commitment, skip construct_ID_vector + commit
            ct = self.ipe.encrypt_with_commitment(C_x, t, m_msg)
            return ct
        # Cache miss — fall back to full computation
        return self.encrypt(mpk, id_val, t, m_msg)

    def keygen_online(self, msk, S, t):
        """Online: generate key using cached digest (fast-path)."""
        from . import redis_cache as rc
        dig, y = rc.get_digest(S)
        if dig is not None:
            sk = self.ipe.key_specific(dig, t)
            return sk
        # Cache miss — fall back to full computation
        y = gen_coeff(S)
        dig = self.ipe.vector_specific(y)
        sk = self.ipe.key_specific(dig, t)
        return sk
