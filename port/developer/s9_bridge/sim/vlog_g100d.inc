/* Standard picture -> the V-Log L picture of the same scene, for V-Log LUTs while the camera is on an ordinary Photo
 * Style. Included by feat_g100d.c. tools/lut_fit.py (standard_to_vlog) does the same in floating point.
 * The tone curve is undone per channel, then: one stop down below the highlights (a LUT made for V-Log expects that
 * exposure; white stays white), Rec.709 -> V-Gamut, V-Log curve. */
static u16 std_inv[256] FAR, vlog_out[257] FAR; static u8 vlog_ready;

int g100d_std_inverse(int code) { return std_inv[code]; }                 /* 8-bit Standard output -> scene value, Q14 */
void g100d_curves_init(void)
{
    if (vlog_ready) return;
    knots s, v; rec_decode(rec_standard, &s); rec_decode(vlog_rec, &v);
    for (int k = 0; k < 256; k++) {
        int want = (k * 16384 + 127) / 255, lo = 0, hi = 16384;
        while (lo < hi) { int m = (lo + hi) >> 1; if (knots_at(&s, m) < want) lo = m + 1; else hi = m; }
        std_inv[k] = (u16)lo;
    }
    for (int k = 0; k <= 256; k++) vlog_out[k] = (u16)((32 << 8) + ((knots_at(&v, k << 6) * 3570 + 512) >> 10));
    vlog_ready = 1;
}
static void vlog_from_standard(int c[3])                                  /* R, G, B, 0..255 in Q8, in place */
{
    static const short G[3][3] = { { 2397, 1322, 377 }, { 322, 3357, 417 }, { 93, 468, 3535 } };
    int x[3], white = std_inv[255];
    for (int i = 0; i < 3; i++) {
        int k = c[i] >> 8, f = c[i] & 255; if (k >= 255) { k = 254; f = 256; }
        int v = std_inv[k] + (((std_inv[k + 1] - std_inv[k]) * f + 128) >> 8), t = v * 16384 / white;
        x[i] = v * 16384 / (32768 - ((t * t) >> 14));
    }
    for (int i = 0; i < 3; i++) {
        int v = (G[i][0] * x[0] + G[i][1] * x[1] + G[i][2] * x[2] + 2048) >> 12, k = v >> 6, f = v & 63;
        c[i] = k >= 256 ? vlog_out[256] : vlog_out[k] + (((vlog_out[k + 1] - vlog_out[k]) * f + 32) >> 6);
    }
}
static void cube_from_standard(int c[3]) { for (int i = 0; i < 3; i++) c[i] >>= 8; vlog_from_standard(c); for (int i = 0; i < 3; i++) c[i] <<= 8; }

/* a finished 9x9x9 table made for V-Log L (LUTnn.GX3) -> the table for a Standard picture,
 * using boundary directional Jacobian extrapolation for out-of-gamut nodes. */
static void table_from_standard(const u8 *src, u8 *dst)
{
    static const int none[3];
    for (int i = 0; i < 729; i++) {
        int p[3], c[3], e[3], o[3], cv[3], out[3]; lb_node(i, p); lb_split(p, c, e);
        for (int k = 0; k < 3; k++) cv[k] = c[k];
        vlog_from_standard(cv); lb_join(cv, none, p); lut9_sample(src, p[0], p[1], p[2], o);
        for (int k = 0; k < 3; k++) out[k] = lb_code(o[k]);
        for (int a = 0; a < 3; a++) {
            if (!e[a]) continue;
            int c2[3], p2[3], o2[3], neg = c[a] > (128 << 8);
            for (int k = 0; k < 3; k++) c2[k] = c[k];
            c2[a] += neg ? -(16 << 8) : (16 << 8);
            vlog_from_standard(c2); lb_join(c2, none, p2); lut9_sample(src, p2[0], p2[1], p2[2], o2);
            for (int k = 0; k < 3; k++) {
                int d = ((lb_code(o2[k]) - lb_code(o[k])) * e[a]) >> 12;
                out[k] += neg ? -d : d;
            }
        }
        for (int k = 0; k < 3; k++) dst[3 * i + k] = lb_six(out[k]);
    }
}
