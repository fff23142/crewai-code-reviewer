import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core2.parameters import params_for, apply

# Apply before importing submodules so they see correct values.
p = params_for(n=2, B=1, sigma_enc=0.0)
apply(p)

from core2.batch_ibe import BatchIBE
from core2.matrix_commitment import gen_coeff, construct_ID_vector


def test():
    print("=" * 60)
    print("Batched IBE test")
    print("=" * 60)
    print(f"n={p['n']}, B={p['B']}, k={p['k']}, q={p['q']}, m={p['m']}, ell={p['ell']}")
    print(f"sigma_enc={p['sigma_enc']}, sigma={p['sigma']}")
    print()

    ibe = BatchIBE()
    mpk, msk = ibe.setup()

    S = ["alice", "bob", "charlie"][:max(1, p['B'])]
    id_in = "alice"
    id_out = "david"
    t_label = 42
    n_trials = 20

    print(f"S = {S}")
    print(f"id_in  = {id_in}")
    print(f"id_out = {id_out}")
    print()

    dig, y = ibe.digest(S)
    sk = ibe.keygen(msk, dig, t_label)

    # m = 1
    ok1 = 0
    for _ in range(n_trials):
        ct = ibe.encrypt(mpk, id_in, t_label, 1)
        r = ibe.decrypt(sk, ct, S, id_in, t_label)
        if r == 1:
            ok1 += 1
    print(f"m=1  in S:    {ok1}/{n_trials}")

    # m = 0
    ok0 = 0
    for _ in range(n_trials):
        ct = ibe.encrypt(mpk, id_in, t_label, 0)
        r = ibe.decrypt(sk, ct, S, id_in, t_label)
        if r == 0:
            ok0 += 1
    print(f"m=0  in S:    {ok0}/{n_trials}")

    # reject — id_out not in S, should return None
    rej = 0
    for _ in range(n_trials):
        ct = ibe.encrypt(mpk, id_out, t_label, 1)
        r = ibe.decrypt(sk, ct, S, id_out, t_label)
        if r is None:
            rej += 1
    print(f"reject:       {rej}/{n_trials}")

    # commitment verification
    print()
    x = construct_ID_vector(id_in, p['B'])
    C_x = mpk['mc'].commit(x)
    Z_x = mpk['mc'].open(x)
    print(f"commit verify: {mpk['mc'].verify(C_x, Z_x, x)}")

    y_vec = gen_coeff(S)
    dot = int(sum(int(x[i]) * int(y_vec[i]) for i in range(min(len(x), len(y_vec)))) % p['q'])
    print(f"x dot y = {dot} (0 if id in S)")

    print()
    if ok1 == n_trials and ok0 == n_trials and rej == n_trials:
        print("All tests passed.")
    else:
        print("Some tests failed.")


if __name__ == "__main__":
    test()
