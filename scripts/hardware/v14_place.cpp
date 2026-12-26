// v14 anakartı için yerleşim arayıcısı (v14_board.py çağırır).
// Yöntem: benzetimli tavlama. Parçalar önce üst üste binebilir; çakışmanın bedeli giderek artar.
// Bedel = hat uzunlukları (kutu yarı çevresi) + bacağına yakın durması gereken parçaların uzaklığı
//         + avlu çakışması + avlular arasında yol ve geçiş için bırakılan payın yenmesi.
// Aynı aramada izinli işlemci bacakları da hatlar arasında değiştirilir.
// Doğruluğun hakemi bu program değil, v14_board.py'deki denetim ve KiCad'dir.
//
// Kullanım: v14_place <girdi.txt> <cikti.txt> <milyon hamle> <tohum>       (uzunluklar 0,01 mm)
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>
using namespace std;

struct Rect { int x0, y0, x1, y1; };
struct Pad { int net, x, y; };
struct Var { vector<Rect> r; vector<Pad> p; Rect box; };     // box: avlunun kutusu
struct Part { vector<Var> v; int fixed; Rect zone; int x, y, k, edge; };    // edge: kart kenarına ve kapalı yere ayrıca bırakılan pay
struct Pull { int a, pa, b, pb; double w, limit; };          // b < 0: pb. işaretin hattına verilen modül pedi
struct Pin { int part, pad; };                               // part < 0: pad. işaretin modül pedi
struct Sig { int net, at; vector<char> ok; };

static vector<Part> P; static vector<Pull> pulls; static vector<vector<int>> pullOf, netOf;
static vector<vector<Pin>> net; static vector<double> weightOf;
static vector<Sig> sig; static vector<pair<int, int>> pads; static vector<int> user;    // user[ped] = işaret ya da -1
static vector<int> solid;                                     // avlusu olan parçalar
static int MW, MH, SOFT; static vector<int> sum;             // kapalı hücreler (0,1 mm), toplam tablosu
static double softW, hardW;

static int rd(FILE *f) { int v; if (fscanf(f, "%d", &v) != 1) exit(2); return v; }
static double rf(FILE *f) { double v; if (fscanf(f, "%lf", &v) != 1) exit(2); return v; }

static double shutArea(int x0, int y0, int x1, int y1) {     // mm2
    int a = max(0, (int)floor(x0 / 10.0)), b = max(0, (int)floor(y0 / 10.0)), c = min(MW, (int)ceil(x1 / 10.0)), d = min(MH, (int)ceil(y1 / 10.0));
    double out = 0;
    if (x0 < 0) out += -x0 * (double)(y1 - y0) / 1e4;
    if (y0 < 0) out += -y0 * (double)(x1 - x0) / 1e4;
    if (x1 > MW * 10) out += (x1 - MW * 10) * (double)(y1 - y0) / 1e4;
    if (y1 > MH * 10) out += (y1 - MH * 10) * (double)(x1 - x0) / 1e4;
    if (a >= c || b >= d) return out;
    auto S = [&](int i, int j) { return sum[j * (MW + 1) + i]; };
    return out + (S(c, d) - S(a, d) - S(c, b) + S(a, b)) * 0.01;
}
static double shut(const Part &a) {
    double c = 0; const int e = a.edge;
    for (auto &r : a.v[a.k].r) c += shutArea(a.x + r.x0 - e, a.y + r.y0 - e, a.x + r.x1 + e, a.y + r.y1 + e);
    return c;
}
static pair<double, double> clash(int i, int j) {            // (sert, yumuşak) çakışma, mm2
    const Part &a = P[i], &b = P[j]; double hard = 0, soft = 0; const Rect &A = a.v[a.k].box, &B = b.v[b.k].box;
    if (a.x + A.x1 + SOFT <= b.x + B.x0 || b.x + B.x1 + SOFT <= a.x + A.x0 || a.y + A.y1 + SOFT <= b.y + B.y0 || b.y + B.y1 + SOFT <= a.y + A.y0) return {0, 0};
    for (auto &r : a.v[a.k].r) for (auto &s : b.v[b.k].r) {
        int w = min(a.x + r.x1, b.x + s.x1) - max(a.x + r.x0, b.x + s.x0), h = min(a.y + r.y1, b.y + s.y1) - max(a.y + r.y0, b.y + s.y0);
        if (w > 0 && h > 0) hard += w * (double)h / 1e4;
        w += SOFT; h += SOFT;
        if (w > 0 && h > 0) soft += w * (double)h / 1e4;
    }
    return {hard, soft};
}
static double space(int i, int skip = -1) {                  // i'nin çakışma bedeli
    const Part &a = P[i]; double hard = shut(a), soft = 0;
    int zx = max(0, a.zone.x0 - a.x) + max(0, a.x - a.zone.x1), zy = max(0, a.zone.y0 - a.y) + max(0, a.y - a.zone.y1);
    hard += (zx + zy) / 100.0;
    for (int j : solid) if (j != i && j != skip) { auto c = clash(i, j); hard += c.first; soft += c.second; }
    return hardW * hard + softW * soft;
}
static void where(const Pin &q, int &x, int &y) {
    if (q.part < 0) { x = pads[sig[q.pad].at].first; y = pads[sig[q.pad].at].second; return; }
    const Part &p = P[q.part]; const Pad &d = p.v[p.k].p[q.pad]; x = p.x + d.x; y = p.y + d.y;
}
static double wire(int n) {
    int x0 = 1 << 30, y0 = x0, x1 = -x0, y1 = -x0, x, y;
    for (auto &q : net[n]) { where(q, x, y); x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y); }
    return net[n].size() < 2 ? 0 : weightOf[n] * (x1 - x0 + y1 - y0) / 100.0;
}
static double pull(int k) {
    const Pull &u = pulls[k]; int x, y, X, Y;
    where({u.a, u.pa}, x, y); where({u.b, u.pb}, X, Y);
    double d = hypot(x - X, y - Y) / 100.0;
    return u.w * (0.25 * d + max(0.0, d - u.limit));
}
static double links(int i) { double c = 0; for (int n : netOf[i]) c += wire(n); for (int k : pullOf[i]) c += pull(k); return c; }

int main(int argc, char **argv) {
    FILE *f = fopen(argv[1], "r"); if (!f) return 2;
    double millions = atof(argv[3]); mt19937_64 rng(atoi(argv[4]));
    MW = rd(f); MH = rd(f); SOFT = rd(f); double softEnd = rf(f);
    sum.assign((MW + 1) * (MH + 1), 0);
    for (int j = 0; j < MH; j++) { vector<char> row(MW + 2); if (fscanf(f, "%s", row.data()) != 1) return 2;
        int run = 0; for (int i = 0; i < MW; i++) { run += row[i] == '1'; sum[(j + 1) * (MW + 1) + i + 1] = sum[j * (MW + 1) + i + 1] + run; } }
    int nn = rd(f); net.resize(nn); weightOf.resize(nn); for (auto &w : weightOf) w = rf(f);
    P.resize(rd(f));
    for (auto &p : P) {
        p.fixed = rd(f); p.x = rd(f); p.y = rd(f); p.k = rd(f); p.zone = {rd(f), 0, 0, 0}; p.zone.y0 = rd(f); p.zone.x1 = rd(f); p.zone.y1 = rd(f); p.edge = rd(f);
        p.v.resize(rd(f));
        for (auto &v : p.v) {
            v.r.resize(rd(f)); v.box = {1 << 28, 1 << 28, -(1 << 28), -(1 << 28)};
            for (auto &r : v.r) { r.x0 = rd(f); r.y0 = rd(f); r.x1 = rd(f); r.y1 = rd(f); v.box = {min(v.box.x0, r.x0), min(v.box.y0, r.y0), max(v.box.x1, r.x1), max(v.box.y1, r.y1)}; }
            v.p.resize(rd(f)); for (auto &d : v.p) { d.net = rd(f); d.x = rd(f); d.y = rd(f); }
        }
    }
    pads.resize(rd(f)); for (auto &d : pads) { d.first = rd(f); d.second = rd(f); }
    user.assign(pads.size(), -1); sig.resize(rd(f));
    for (int i = 0; i < (int)sig.size(); i++) { auto &s = sig[i]; s.net = rd(f); s.at = rd(f); s.ok.assign(pads.size(), 0); for (int n = rd(f); n--;) s.ok[rd(f)] = 1; user[s.at] = i; }
    pulls.resize(rd(f)); for (auto &u : pulls) { u.a = rd(f); u.pa = rd(f); u.b = rd(f); u.pb = rd(f); u.w = rf(f); u.limit = rf(f); }
    fclose(f);
    int N = P.size(); for (int i = 0; i < N; i++) if (!P[i].v[0].r.empty()) solid.push_back(i);
    netOf.resize(N); pullOf.resize(N);
    vector<vector<int>> pullSig(sig.size());
    for (int i = 0; i < N; i++) { auto &q = P[i].v[0].p; for (int k = 0; k < (int)q.size(); k++) if (q[k].net >= 0) { net[q[k].net].push_back({i, k}); netOf[i].push_back(q[k].net); }
        sort(netOf[i].begin(), netOf[i].end()); netOf[i].erase(unique(netOf[i].begin(), netOf[i].end()), netOf[i].end()); }
    for (int i = 0; i < (int)sig.size(); i++) net[sig[i].net].push_back({-1, i});
    for (int k = 0; k < (int)pulls.size(); k++) { auto &u = pulls[k]; pullOf[u.a].push_back(k); if (u.b >= 0) pullOf[u.b].push_back(k); else pullSig[u.pb].push_back(k); }
    vector<int> live; for (int i = 0; i < N; i++) if (!P[i].fixed) live.push_back(i);
    auto U = [&] { return (rng() >> 11) * 0x1.0p-53; };
    auto snap = [](double v) { return (int)lround(v / 5) * 5; };
    auto total = [&](bool hardOnly) { double c = 0; if (!hardOnly) { for (int n = 0; n < nn; n++) c += wire(n); for (int k = 0; k < (int)pulls.size(); k++) c += pull(k); }
        for (int i = 0; i < N; i++) { const Part &a = P[i]; if (!a.fixed) c += (hardOnly ? 1 : hardW) * shut(a);
            if (!a.v[a.k].r.empty()) for (int j : solid) if (j < i) { auto q = clash(i, j); c += (hardOnly ? 1 : hardW) * q.first + (hardOnly ? 0 : softW * q.second); } } return c; };
    auto env = [](const char *k, double d) { const char *v = getenv(k); return v ? atof(v) : d; };
    const double T0 = env("T0", 25), T1 = env("T1", 0.03), H0 = env("H0", 3), H1 = env("H1", 400); const int64_t steps = (int64_t)(millions * 1e6);
    vector<Part> best; vector<Sig> bestSig; double bestCost = 1e30;
    for (int64_t s = 0; s < steps; s++) {
        double t = (double)s / steps, T = T0 * pow(T1 / T0, t), reach = 2000 * pow(5.0 / 2000, min(1.0, t * 1.15));
        if (s % 4096 == 0) { hardW = H0 * pow(H1 / H0, t); softW = softEnd * pow(t, 1.5); }
        double u = U();
        if (u < 0.08 && sig.size() > 1) {                    // iki işlemci bacağını değiştir (ya da boş bacağa geç)
            int i = rng() % sig.size(), to = rng() % pads.size(), from = sig[i].at, j = user[to];
            if (to == from || !sig[i].ok[to] || (j >= 0 && !sig[j].ok[from])) continue;
            auto cost = [&] { double c = wire(sig[i].net); for (int k : pullSig[i]) c += pull(k); if (j >= 0) { c += wire(sig[j].net); for (int k : pullSig[j]) c += pull(k); } return c; };
            double before = cost(); sig[i].at = to; user[to] = i; user[from] = j; if (j >= 0) sig[j].at = from;
            double d = cost() - before;
            if (d > 0 && U() >= exp(-d / T)) { sig[i].at = from; user[from] = i; user[to] = j; if (j >= 0) sig[j].at = to; }
            continue;
        }
        int i = live[rng() % live.size()]; Part &a = P[i]; int x = a.x, y = a.y, k = a.k;
        if (u < 0.25) {                                      // iki parçanın yerini değiştir
            int j = live[rng() % live.size()]; if (i == j) continue; Part &b = P[j]; int X = b.x, Y = b.y, K = b.k;
            double before = links(i) + links(j) + space(i) + space(j, i);
            swap(a.x, b.x); swap(a.y, b.y); if (rng() % 2) a.k = rng() % a.v.size(); if (rng() % 2) b.k = rng() % b.v.size();
            double d = links(i) + links(j) + space(i) + space(j, i) - before;    // ortak hatlar iki kez sayılır; işaret değişmez
            if (d > 0 && U() >= exp(-d / T)) { a.x = x; a.y = y; a.k = k; b.x = X; b.y = Y; b.k = K; }
            continue;
        }
        double before = links(i) + space(i);
        if (u < 0.35) a.k = rng() % a.v.size();
        a.x = snap(a.x + (2 * U() - 1) * reach); a.y = snap(a.y + (2 * U() - 1) * reach);
        double d = links(i) + space(i) - before;
        if (d > 0 && U() >= exp(-d / T)) { a.x = x; a.y = y; a.k = k; }
        if (t > 0.9 && s % 20000 == 0 && total(true) < 1e-9) { double c = total(false) - 0; if (c < bestCost) { bestCost = c; best = P; bestSig = sig; } }
    }
    if (total(true) < 1e-9 && total(false) < bestCost) { best = P; bestSig = sig; }
    if (!best.empty()) { P = best; sig = bestSig; }
    double length = 0, far = 0; for (int n = 0; n < nn; n++) length += wire(n); for (int k = 0; k < (int)pulls.size(); k++) far += pull(k);
    f = fopen(argv[2], "w"); fprintf(f, "%.4f %.2f %.2f\n", total(true), length, far);
    for (auto &p : P) fprintf(f, "%d %d %d\n", p.x, p.y, p.k);
    for (auto &s : sig) fprintf(f, "%d\n", s.at);
    fclose(f);
}
