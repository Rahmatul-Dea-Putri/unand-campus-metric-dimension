"""
Dimensi Metrik Graf Jaringan Pipa Air Universitas Andalas
Kelompok 16 - FMIPA Universitas Andalas

Kebutuhan pustaka:
networkx==3.7
numpy==2.4.6
pandas==2.2.3
scipy==1.16.3
matplotlib==3.10.0
openpyxl>=3.1
"""

import networkx as nx
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix
import json
import os

# =====================================================================
# 1. MEMBANGUN GRAF
# =====================================================================
def build_graph(edge_file="edges.csv", node_file="nodes.csv"):
    G = nx.Graph()
    df_nodes = pd.read_csv(node_file)
    for _, row in df_nodes.iterrows():
        G.add_node(row["Kode"], nama=row["Nama_Gedung"], kawasan=row["Kawasan"])
    df_edges = pd.read_csv(edge_file)
    for _, row in df_edges.iterrows():
        G.add_edge(row["Source"], row["Target"])
    return G


# =====================================================================
# 2. RINGKASAN GRAF (TERMASUK DIAMETER)
# =====================================================================
def graph_summary(G):
    n = G.number_of_nodes()
    m = G.number_of_edges()
    degs = dict(G.degree())
    return {
        "n_simpul": n,
        "m_sisi": m,
        "terhubung": nx.is_connected(G),
        "derajat_min": min(degs.values()),
        "derajat_maks": max(degs.values()),
        "rata_derajat": 2 * m / n,
        "siklomatik": m - n + 1,
        "diameter": nx.diameter(G),
    }


# =====================================================================
# 3. MATRIKS JARAK
# =====================================================================
def distance_matrix(G):
    nodes = list(G.nodes())
    n = len(nodes)
    D = np.zeros((n, n), dtype=int)
    for i, u in enumerate(nodes):
        for v, d in nx.single_source_shortest_path_length(G, u).items():
            D[i, nodes.index(v)] = d
    return nodes, D


# =====================================================================
# 4. SOLVER ILP (BASIS UTAMA + BASIS ALTERNATIF)
# =====================================================================
def build_resolving_constraints(nodes, D):
    n = len(nodes)
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    A = lil_matrix((len(pairs), n), dtype=float)
    for r, (i, j) in enumerate(pairs):
        diff = np.where(D[i] != D[j])[0]
        A[r, diff] = 1.0
    return A.tocsr(), pairs


def solve_ilp_basis(G, excluded_bases=None):
    nodes, D = distance_matrix(G)
    n = len(nodes)
    A, pairs = build_resolving_constraints(nodes, D)
    constraints = [LinearConstraint(A, lb=1, ub=np.inf)]

    if excluded_bases:
        for base_idx in excluded_bases:
            row = np.zeros((1, n))
            row[0, base_idx] = 1.0
            constraints.append(LinearConstraint(row, lb=0, ub=len(base_idx) - 1))

    res = milp(
        c=np.ones(n),
        constraints=constraints,
        integrality=np.ones(n),
        bounds=Bounds(0, 1),
    )
    if not res.success:
        raise RuntimeError(f"ILP gagal: {res.message}")

    chosen_idx = [i for i, val in enumerate(res.x) if val > 0.5]
    basis = [nodes[i] for i in chosen_idx]
    return basis, int(round(res.fun)), nodes, D


# =====================================================================
# 5. METODE GREEDY (PEMBANDING)
# =====================================================================
def greedy_basis(G):
    nodes, D = distance_matrix(G)
    n = len(nodes)
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    unresolved = set(pairs)
    chosen = []

    while unresolved:
        best_w, best_count = None, -1
        for w in range(n):
            if w in chosen:
                continue
            count = sum(1 for (u, v) in unresolved if D[u][w] != D[v][w])
            if count > best_count:
                best_count, best_w = count, w
        chosen.append(best_w)
        unresolved = {(u, v) for (u, v) in unresolved if D[u][best_w] == D[v][best_w]}

    return [nodes[i] for i in chosen]


# =====================================================================
# 6. VERIFIKASI VEKTOR JARAK
# =====================================================================
def verify_resolving_set(G, basis):
    nodes, D = distance_matrix(G)
    basis_idx = [nodes.index(b) for b in basis]
    vectors = {}
    for i, v in enumerate(nodes):
        vec = tuple(int(D[i][b]) for b in basis_idx)
        vectors.setdefault(vec, []).append(v)
    duplicates = {vec: vs for vec, vs in vectors.items() if len(vs) > 1}
    return vectors, duplicates


# =====================================================================
# 7. VISUALISASI
# =====================================================================
def plot_graph(G, basis, out_file="output/graf_sensor.png"):
    plt.figure(figsize=(14, 10))
    pos = nx.spring_layout(G, seed=42, k=0.35)

    nx.draw_networkx_edges(G, pos, alpha=0.3, width=0.8)
    nx.draw_networkx_nodes(G, pos, node_size=80, node_color="lightgray")

    if basis:
        nx.draw_networkx_nodes(
            G, pos, nodelist=basis, node_size=250,
            node_color="red", label="Sensor (Basis W)"
        )
        nx.draw_networkx_labels(
            G, pos, labels={b: b for b in basis},
            font_size=8, font_color="darkred"
        )

    plt.title("Jaringan Pipa Air UNAND dan Sebaran Sensor (Basis W)")
    plt.legend()
    plt.axis("off")
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    plt.savefig(out_file, dpi=300, bbox_inches="tight")
    plt.close()


# =====================================================================
# 8. MAIN PROGRAM
# =====================================================================
if __name__ == "__main__":
    print("=== Dimensi Metrik Graf Jaringan Pipa Air UNAND ===")
    G = build_graph()

    summary = graph_summary(G)
    print("\n[Ringkasan Graf]")
    for k, v in summary.items():
        print(f"  {k}: {v}")

    print("\n[Menjalankan ILP Basis Utama...]")
    basis, obj, nodes, D = solve_ilp_basis(G)
    print(f"  Dimensi metrik (nilai objektif): {obj}")
    print(f"  Basis W: {basis}")

    vectors, duplicates = verify_resolving_set(G, basis)
    print(f"  Vektor unik: {len(vectors)}/{len(nodes)}")
    print(f"  Duplikat: {duplicates if duplicates else 'Tidak ada'}")

    print("\n[Menjalankan Greedy...]")
    greedy = greedy_basis(G)
    print(f"  Basis Greedy ({len(greedy)} sensor): {greedy}")

    n = G.number_of_nodes()
    print("\n[Efisiensi]")
    print(f"  Pemantauan penuh : {n} sensor (100%)")
    print(f"  Greedy           : {len(greedy)} sensor ({len(greedy)/n*100:.2f}%), "
          f"reduksi {(1-len(greedy)/n)*100:.2f}%")
    print(f"  ILP              : {len(basis)} sensor ({len(basis)/n*100:.2f}%), "
          f"reduksi {(1-len(basis)/n)*100:.2f}%")
    print(f"  Batas atas Chartrand (n - diam(G)): {n - summary['diameter']}")

    print("\n[Mencari basis alternatif...]")
    alt_bases = []
    excluded = [[nodes.index(b) for b in basis]]
    for i in range(1, 4):
        try:
            alt, alt_obj, _, _ = solve_ilp_basis(G, excluded_bases=excluded)
            alt_bases.append(alt)
            excluded.append([nodes.index(b) for b in alt])
            print(f"  Basis Alternatif {i}: {alt}")
        except RuntimeError:
            print(f"  Tidak ada basis alternatif ke-{i}.")
            break

    os.makedirs("output", exist_ok=True)
    result = {
        "ringkasan_graf": {
            k: (v if not isinstance(v, dict) else {str(kk): int(vv) for kk, vv in v.items()})
            for k, v in summary.items()
        },
        "dimensi_metrik": obj,
        "basis_ILP": basis,
        "basis_alternatif": alt_bases,
        "basis_greedy": greedy,
        "vektor_unik": len(vectors),
        "duplikat": {str(k): v for k, v in duplicates.items()},
    }
    with open("output/hasil_penelitian.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    plot_graph(G, basis)
    print("\n[OK] hasil_penelitian.json dan graf_sensor.png tersimpan di folder 'output/'.")