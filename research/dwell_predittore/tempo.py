import pickle, time, numpy as np, pr as p, lightgbm as lgb
T = pickle.load(open(p.K / "T.pkl", "rb")); a = p.TRIM[-5]; X = np.concatenate([p.matrice(t, True)[t["fine"] < a] for t in T.values()]).astype(np.float32); Y = np.concatenate([t["R"][t["fine"] < a] for t in T.values()]); print(X.shape)
P = dict(objective="l2", learning_rate=.03, num_leaves=8, min_data_in_leaf=200, feature_fraction=.5, bagging_fraction=.7, bagging_freq=1, lambda_l2=20, verbose=-1, seed=0, num_threads=1)
for n, q in (("base", {}), ("col", dict(force_col_wise=True)), ("63", dict(force_col_wise=True, max_bin=63))):
    t0 = time.time(); D = lgb.Dataset(X, Y, params=q).construct(); t1 = time.time(); g = lgb.train({**P, **q}, D, 200); print(n, round(t1 - t0, 2), round(time.time() - t1, 2), np.corrcoef(g.predict(X), Y)[0, 1].round(4))
D = lgb.Dataset(X, Y, params=dict(force_col_wise=True), free_raw_data=False).construct(); t0 = time.time(); S = D.subset(np.arange(30000)).construct(); print("subset", round(time.time() - t0, 2))
