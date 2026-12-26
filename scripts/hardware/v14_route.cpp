// v14 anakartı için ızgara üzerinde iz çekici (v14_board.py çağırır). Kaynağı v84_rev_a_route.cpp; farkları: aynı hattın
// geçişleri arasındaki en az uzaklık (OWN, hücre) dışarıdan verilir, çünkü buradaki delikler daha büyüktür; çok uçlu
// hatlarda her adımda yalnız en yakın uca gidilir (daha hızlı).
// Yöntem: PathFinder. Hatlar önce üst üste binebilir; her turda çakışan yerin bedeli artar, çakışan
// hatlar sökülüp yeniden çekilir. Sonunda çakışan kalırsa o hatlar sökülür ve çekilmemiş sayılır.
// Doğruluğun hakemi bu program değil, KiCad'in denetimidir.
//
// Kullanım: v14_route <girdi.bin> <cikti.txt> <en çok tur> <tohum>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <queue>
#include <random>
#include <vector>
using namespace std;

static int W, H, L, N, C;                 // ızgara, iz katmanı, hat sayısı, iz sınıfı (son sınıf: geçiş)
static vector<float> layerCost;            // katmanın yol bedeli: iç düzlemde az iz olsun
static float VIA_COST, FAR = 30.f, HASTE = 1.3f, YIELD = 0.1f;     // YIELD: kritik hattın kalabalığa verdiği pay; küçükse yolu öbür hatlar açar
static vector<vector<int16_t>> fixedMap;  // [sınıf*L + katman], [C*L] geçiş: 0 boş, n yalnız hat n, -1 kapalı
static vector<vector<uint8_t>> cong;      // aynı düzen: buraya merkez koyarsam çakışacağım hat sayısı
static vector<float> hist, histV;
static int splitLayer;                    // aynı zamanda düzlem olan iz katmanı: izler düzlemi böler
static vector<int16_t> whole, owner;      // o düzlemin olabileceği hücreler; owner: izler çizildikten sonra kalan en büyük parça (hattın numarası)
static vector<vector<pair<int, int>>> planeDisc;    // sınıfa göre: izin (son sınıf: geçişin) düzlemden sildiği daire
struct Term { int layer, direct; vector<int> cells; };   // direct: kendi geçişiyle düzleme inmeli, ize bağlanması yetmez
struct Net { int cls, plane, first;       // plane: 0 yok, 1 bütün düzlem, 2 bölünmüş düzlemdeki kendi parçası
             vector<Term> terms; vector<vector<int>> paths; vector<int> vias; int failed = 0; bool closed = false;
             vector<vector<int>> marks; };
static vector<Net> nets;
struct Off { int dx, dy; };
static vector<vector<Off>> disc;          // [a*(C+1)+b]: a sınıfı bakırın b sınıfı merkeze yasakladığı daire

static int rd(FILE *f) { int v; if (fread(&v, 4, 1, f) != 1) exit(2); return v; }
static float rf(FILE *f) { float v; if (fread(&v, 4, 1, f) != 1) exit(2); return v; }

static int OWN = 10;                      // aynı hattın iki geçişi arasında en az bu kadar hücre
static vector<int> stampA; static int stampId = 0;

static void collect(Net &n) {             // hattın bakırının kapattığı hücreler, harita başına bir kez
    n.marks.assign(C * L + 1, {});
    auto add = [&](int from, int b, int layer, const vector<int> &cells) {
        int m = b == C ? C * L : b * L + layer;
        for (int c : cells) {
            int x = c % W, y = c / W;
            for (auto &o : disc[from * (C + 1) + b]) {
                int X = x + o.dx, Y = y + o.dy;
                if (X < 0 || Y < 0 || X >= W || Y >= H) continue;
                int k = Y * W + X;
                if (stampA[k] != stampId) { stampA[k] = stampId; n.marks[m].push_back(k); }
            }
        }
    };
    vector<vector<int>> byLayer(L);
    for (auto &p : n.paths) for (int v : p) byLayer[v / (W * H)].push_back(v % (W * H));
    for (int b = 0; b < C; b++) for (int l = 0; l < L; l++) {
        ++stampId; add(n.cls, b, l, byLayer[l]); add(C, b, l, n.vias);
    }
    ++stampId;
    for (int l = 0; l < L; l++) add(n.cls, C, l, byLayer[l]);
    add(C, C, 0, n.vias);
}
static void commit(Net &n, int s) { for (size_t m = 0; m < n.marks.size(); m++) for (int k : n.marks[m]) cong[m][k] += s; }

static void split() {                     // owner: düzlemin izlerle bölündükten sonraki en büyük parçası. Küçük parçaya inen geçiş boşa gider
    vector<char> cut(W * H, 0);
    auto wipe = [&](int cls, int c) { int x = c % W, y = c / W; for (auto &o : planeDisc[cls]) { int X = x + o.first, Y = y + o.second; if (X >= 0 && Y >= 0 && X < W && Y < H) cut[Y * W + X] = 1; } };
    for (int id = 1; id <= N; id++) { Net &n = nets[id]; if (n.plane == 2) continue;
        for (auto &p : n.paths) for (int v : p) if (v / (W * H) == splitLayer) wipe(n.cls, v % (W * H));
        for (int c : n.vias) wipe(C, c); }
    vector<int> part(W * H, 0), size(1, 0), stack; int parts = 0, big = 0;
    for (int s = 0; s < W * H; s++) if (whole[s] && !cut[s] && !part[s]) {
        part[s] = ++parts; size.push_back(0); stack.push_back(s);
        while (!stack.empty()) { int c = stack.back(); stack.pop_back(); size[parts]++; int x = c % W, y = c / W;
            for (int d = 0; d < 4; d++) { int X = x + (d == 0) - (d == 1), Y = y + (d == 2) - (d == 3); if (X < 0 || Y < 0 || X >= W || Y >= H) continue;
                int k = Y * W + X; if (whole[k] && !cut[k] && !part[k]) { part[k] = parts; stack.push_back(k); } } }
        if (size[parts] > size[big]) big = parts;
    }
    for (int c = 0; c < W * H; c++) owner[c] = part[c] && part[c] == big ? whole[c] : 0;
}

struct Q { float f; int v; bool operator<(const Q &o) const { return f > o.f; } };
static vector<float> dist; static vector<int> from, seen, goalMark, ownVia; static int seenId = 0, goalId = 0, ownId = 0;

static bool route(int id, Net &n, float pres, bool hard) {
    n.paths.clear(); n.vias.clear(); n.failed = 0;
    const float y1 = n.first ? YIELD : 1.f; pres *= y1;
    int A = W * H; ++ownId;
    vector<int> tree;                     // bağlanmış hücreler (katman*A + hücre)
    vector<char> done(n.terms.size(), 0);
    auto termNodes = [&](int t, vector<int> &out) {      // pedin, izin merkezini koyabileceği hücreleri; hiç yoksa hepsi
        auto &F = fixedMap[n.cls * L + n.terms[t].layer]; size_t before = out.size();
        for (int c : n.terms[t].cells) if (!F[c] || F[c] == id) out.push_back(n.terms[t].layer * A + c);
        if (out.size() == before) for (int c : n.terms[t].cells) out.push_back(n.terms[t].layer * A + c);
    };
    if (!n.plane) { termNodes(0, tree); done[0] = 1; }
    int left = n.terms.size() - (n.plane ? 0 : 1);
    auto &V = fixedMap[C * L]; auto &VC = cong[C * L];
    while (left > 0) {
        // Düzlem hattı: her ped ayrı ayrı düzleme (yeni geçiş) ya da hattın kendi izine gider.
        // Öbürleri: ağaçtan en yakın bağlanmamış pede.
        vector<int> src; int single = -1, target = 0;
        ++goalId;
        int gx0 = W, gx1 = 0, gy0 = H, gy1 = 0;
        if (n.plane) {
            for (size_t t = 0; t < n.terms.size(); t++) if (!done[t]) { single = t; break; }
            termNodes(single, src);
            if (!n.terms[single].direct) for (int v : tree) goalMark[v] = goalId;
        } else {
            src = tree; float close = 1e9f;
            for (size_t t = 0; t < n.terms.size(); t++) if (!done[t]) {
                int c = n.terms[t].cells[n.terms[t].cells.size() / 2], x = c % W, y = c / W;
                for (int v : tree) { int k = v % A, dx = abs(k % W - x), dy = abs(k / W - y); float e = max(dx, dy) + 0.41421f * min(dx, dy); if (e < close) { close = e; target = t; } }
            }
            for (int c : n.terms[target].cells) {
                goalMark[n.terms[target].layer * A + c] = goalId;
                gx0 = min(gx0, c % W); gx1 = max(gx1, c % W); gy0 = min(gy0, c / W); gy1 = max(gy1, c / W);
            }
        }
        auto h = [&](int v) -> float {
            if (n.plane) return 0;
            int c = v % A, x = c % W, y = c / W;
            int dx = max(0, max(gx0 - x, x - gx1)), dy = max(0, max(gy0 - y, y - gy1));
            return HASTE * (max(dx, dy) + 0.41421f * min(dx, dy));      // HASTE > 1: hedefe daha doğrudan gider, biraz daha uzun yol çıkabilir
        };
        ++seenId; priority_queue<Q> q;
        for (int v : src) { seen[v] = seenId; dist[v] = 0; from[v] = -1; q.push({h(v), v}); }
        int hit = -1; bool planeHit = false;
        const float far = single >= 0 && n.terms[single].direct ? FAR : 1.f;     // ağır akım: geçiş pedin içinde kalsın
        while (!q.empty()) {
            Q t = q.top(); q.pop();
            int v = t.v; float d = dist[v];
            if (t.f > d + h(v) + 1e-3f) continue;
            if (goalMark[v] == goalId) { hit = v; break; }
            int l = v / A, c = v % A, x = c % W, y = c / W;
            if (n.plane && v < 0) break;
            auto &F = fixedMap[n.cls * L + l]; auto &G = cong[n.cls * L + l];
            for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) {
                if (!dx && !dy) continue;
                int X = x + dx, Y = y + dy;
                if (X < 0 || Y < 0 || X >= W || Y >= H) continue;
                int k = Y * W + X, u = l * A + k;
                if (F[k] && F[k] != id) continue;
                if (hard && G[k]) continue;
                float w = far * layerCost[l] * (dx && dy ? 1.41421f : 1.f) * (1 + y1 * hist[u]) * (1 + pres * G[k]), nd = d + w;
                if (seen[u] != seenId || nd < dist[u] - 1e-4f) { seen[u] = seenId; dist[u] = nd; from[u] = v; q.push({nd + h(u), u}); }
            }
            bool viaOk = (!V[c] || V[c] == id) && !(hard && VC[c]) && ownVia[c] != ownId;
            if (viaOk) {
                float w = VIA_COST * (1 + y1 * histV[c]) * (1 + pres * VC[c]);
                bool used = single >= 0 && n.terms[single].direct && find(n.vias.begin(), n.vias.end(), c) != n.vias.end();
                if (!used && (n.plane == 1 || (n.plane == 2 && owner[c] == id))) {    // düzleme inen geçiş: sanal hedef
                    int u = L * A; float nd = d + w;
                    if (seen[u] != seenId || nd < dist[u] - 1e-4f) { seen[u] = seenId; dist[u] = nd; from[u] = v; q.push({nd, u}); }
                }
                for (int m = 0; m < L; m++) if (m != l) {
                    auto &F2 = fixedMap[n.cls * L + m];
                    if (F2[c] && F2[c] != id) continue;
                    int u = m * A + c; float nd = d + w;
                    if (seen[u] != seenId || nd < dist[u] - 1e-4f) { seen[u] = seenId; dist[u] = nd; from[u] = v; q.push({nd + h(u), u}); }
                }
            }
            if (!q.empty() && q.top().v == L * A) { planeHit = true; hit = from[L * A]; break; }
        }
        if (hit < 0) {
            done[n.plane ? single : target] = 1; n.failed++; left--; continue;
        }
        vector<int> path; for (int v = hit; v >= 0; v = from[v]) path.push_back(v);
        auto addVia = [&](int c) {
            if (find(n.vias.begin(), n.vias.end(), c) != n.vias.end()) return;      // var olan geçişten bir daha geçiyor
            n.vias.push_back(c); int x = c % W, y = c / W;
            for (int dy = -OWN; dy <= OWN; dy++) for (int dx = -OWN; dx <= OWN; dx++) if ((dx || dy) && dx * dx + dy * dy < OWN * OWN) {
                int X = x + dx, Y = y + dy; if (X >= 0 && Y >= 0 && X < W && Y < H) ownVia[Y * W + X] = ownId;
            }
            for (int m = 0; m < L; m++) { auto &F2 = fixedMap[n.cls * L + m]; if (!F2[c] || F2[c] == id) tree.push_back(m * A + c); }
        };
        for (size_t i = 1; i < path.size(); i++) if (path[i] / A != path[i - 1] / A) addVia(path[i] % A);
        if (planeHit) addVia(path[0] % A);
        for (int v : path) tree.push_back(v);
        if (n.plane) { done[single] = 1; termNodes(single, tree); }
        else { done[target] = 1; termNodes(target, tree); }
        left--; n.paths.push_back(path);
    }
    return n.failed == 0;
}

static vector<int> crowded(const Net &n) {    // aynı hattın birbirine fazla yakın geçişleri (delikler arası en az 0,2 mm)
    vector<int> out;
    for (size_t i = 0; i < n.vias.size(); i++) for (size_t j = 0; j < i; j++) {
        int dx = n.vias[i] % W - n.vias[j] % W, dy = n.vias[i] / W - n.vias[j] / W;
        if (dx * dx + dy * dy < OWN * OWN) { out.push_back(n.vias[i]); break; }
    }
    return out;
}

static int conflicts(Net &n) {            // hattın kendisi sökülmüşken: üstüne bindiği hücre sayısı
    int A = W * H, k = 0;
    for (auto &p : n.paths) for (int v : p) if (cong[n.cls * L + v / A][v % A]) k++;
    for (int c : n.vias) if (cong[C * L][c]) k += 4;
    k += 4 * crowded(n).size();
    return k;
}

int main(int argc, char **argv) {
    FILE *f = fopen(argv[1], "rb"); if (!f) return 2;
    int rounds = atoi(argv[3]); mt19937 rng(atoi(argv[4]));
    W = rd(f); H = rd(f); L = rd(f); N = rd(f); C = rd(f); VIA_COST = rf(f); layerCost.resize(L); for (auto &c : layerCost) c = rf(f);
    int A = W * H;
    vector<float> reach((C + 1) * (C + 1)); for (auto &r : reach) r = rf(f);
    disc.resize(reach.size());
    for (size_t i = 0; i < reach.size(); i++) { int r = ceil(reach[i]);
        for (int y = -r; y <= r; y++) for (int x = -r; x <= r; x++) if (x * x + y * y < reach[i] * reach[i] - 1e-4) disc[i].push_back({x, y}); }
    fixedMap.assign(C * L + 1, vector<int16_t>(A));
    for (auto &m : fixedMap) if (fread(m.data(), 2, A, f) != (size_t)A) return 2;
    whole.resize(A); if (fread(whole.data(), 2, A, f) != (size_t)A) return 2;
    owner = whole; splitLayer = rd(f); planeDisc.resize(C + 1);
    for (auto &d : planeDisc) { float r = rf(f); int k = ceil(r); for (int y = -k; y <= k; y++) for (int x = -k; x <= k; x++) if (x * x + y * y < r * r) d.push_back({x, y}); }
    cong.assign(C * L + 1, vector<uint8_t>(A, 0)); hist.assign(A * L, 0); histV.assign(A, 0);
    nets.resize(N + 1);
    for (int i = 1; i <= N; i++) { auto &n = nets[i]; n.cls = rd(f); n.plane = rd(f); n.first = rd(f); n.terms.resize(rd(f));
        for (auto &t : n.terms) { t.layer = rd(f); t.direct = rd(f); t.cells.resize(rd(f)); for (int &c : t.cells) c = rd(f); } }
    fclose(f);
    stampA.assign(A, 0); dist.assign(A * L + 1, 0); from.assign(A * L + 1, -1); seen.assign(A * L + 1, 0); goalMark.assign(A * L + 1, 0); ownVia.assign(A, 0);
    vector<int> order; for (int i = 1; i <= N; i++) if (nets[i].terms.size() > (nets[i].plane ? 0u : 1u)) order.push_back(i);
    auto env = [](const char *k, float d) { const char *v = getenv(k); return v ? (float)atof(v) : d; };
    OWN = env("OWN", OWN); YIELD = env("YIELD", YIELD); FAR = env("FAR", FAR); HASTE = env("HASTE", HASTE);
    float grow = env("GROW", 1.25), cap = env("CAP", 60), hs = env("HIST", 1); VIA_COST = env("VIA", VIA_COST);
    float pres = 0.5; int best = 1 << 30; vector<Net> keep; vector<pair<int, int>> shut;
    for (int it = 0; it < rounds; it++) {
        shuffle(order.begin(), order.end(), rng);
        if (it) split();
        auto lost = [&](const Net &n) { if (n.plane == 2) for (int c : n.vias) if (!owner[c]) return true; return false; };      // düzlemin kopan parçasına inmiş
        int bad = 0, cells = 0, fail = 0;
        for (int id : order) {
            Net &n = nets[id];
            if (it) { commit(n, -1); int k = conflicts(n); if (!k && !lost(n) && (!n.failed || n.closed) && rng() % 20) { commit(n, 1); continue; } }
            route(id, n, pres, false); collect(n); commit(n, 1);
            if (!it && n.failed) { shut.push_back({id, n.failed}); n.closed = true; }     // kart boşken bile ulaşılamıyor
        }
        split();
        for (int id : order) { Net &n = nets[id]; commit(n, -1); int k = conflicts(n) + 4 * lost(n); commit(n, 1); fail += n.failed; if (k) { bad++; cells += k; } }
        for (int id : order) { Net &n = nets[id]; commit(n, -1);
            for (auto &p : n.paths) for (int v : p) if (cong[n.cls * L + v / A][v % A]) hist[v] += hs;
            for (int c : n.vias) if (cong[C * L][c]) histV[c] += hs;
            for (int c : crowded(n)) histV[c] += hs;
            commit(n, 1); }
        int score = cells + fail * 1000; if (score < best) { best = score; keep = nets; }
        if (it % 10 == 0 || !bad) { fprintf(stderr, "tur %d: çakışan hat %d, hücre %d, ulaşamayan %d\n", it, bad, cells, fail); }
        if (!bad) break;
        pres = min(pres * grow, cap);
    }
    // Çakışanları sök, sonra yalnız boş yerden yeniden dene; kalan çekilmemiştir.
    for (auto &c : cong) fill(c.begin(), c.end(), 0);
    nets = keep; for (int id : order) commit(nets[id], 1);
    for (;;) {
        int worst = 0, who = 0;
        for (int id : order) { Net &n = nets[id]; if (n.paths.empty()) continue; commit(n, -1); int k = conflicts(n); commit(n, 1); if (k > worst) { worst = k; who = id; } }
        if (!who) break;
        Net &n = nets[who]; commit(n, -1); route(who, n, 0, true); collect(n); commit(n, 1);
    }
    split(); for (int id : order) if (nets[id].plane == 2) { Net &n = nets[id]; commit(n, -1); route(id, n, 0, true); collect(n); commit(n, 1); }
    for (int pass = 0; pass < 3; pass++) for (int id : order) if (nets[id].failed) { Net &n = nets[id], old = n; commit(n, -1); route(id, n, 0, true); if (n.failed > old.failed) n = old; collect(n); commit(n, 1); }
    int failed = 0, total = 0; f = fopen(argv[2], "w");
    for (int id : order) { Net &n = nets[id]; failed += n.failed; total += n.terms.size() - (n.plane ? 0 : 1);
        fprintf(f, "hat %d %d\n", id, n.failed);
        for (auto &p : n.paths) { fprintf(f, "yol"); for (int v : p) fprintf(f, " %d,%d,%d", v / A, v % A % W, v % A / W); fprintf(f, "\n"); }
        for (int c : n.vias) fprintf(f, "gecis %d,%d\n", c % W, c / W); }
    for (auto &s : shut) fprintf(f, "kapali %d %d\n", s.first, s.second);
    fprintf(f, "toplam %d %d\n", total, failed); fclose(f);
    fprintf(stderr, "bağlantı %d, çekilemeyen %d\n", total, failed);
}
