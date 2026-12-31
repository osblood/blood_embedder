// Products with weights of 8 bits on a processor with AVX-512 VNNI: one instruction (vpdpbusd) multiplies 64 pairs of
// 8 bits and adds them up in whole numbers of 32 bits. Blood has it as `u8x64.usdot`, but only makes the instruction in
// a program that is built for such a processor alone; here two functions are, and small.blood calls them only when the
// processor has it. The sums are exact, so they are those of the kernels in Blood.
#include <stddef.h>
#include <stdint.h>

#if defined(__x86_64__)
#include <immintrin.h>
#define QUICK __attribute__((target("avx512f,avx512bw,avx512vl,avx512dq,avx512vnni")))

// `rows` rows of `a` times `panels` panels of 16 columns. Both are constants where this is used, so all sums are registers.
QUICK static inline __attribute__((always_inline)) void block(int rows, int panels, size_t k, const uint8_t *a, size_t lda,
    const int8_t *b, size_t apart, const float *by, const int32_t *sums, int32_t zero, float *c, size_t ldc) {
    __m512i s[24];
#pragma clang loop unroll(full)
    for (int i = 0; i < rows * panels; i++) s[i] = _mm512_setzero_si512();
    for (size_t t = 0; t < k; t++) {
        __m512i w[4];
#pragma clang loop unroll(full)
        for (int p = 0; p < panels; p++) w[p] = _mm512_loadu_si512(b + p * apart + t * 64);
#pragma clang loop unroll(full)
        for (int r = 0; r < rows; r++) {
            int32_t four;
            __builtin_memcpy(&four, a + r * lda + t * 4, 4);
            __m512i x = _mm512_set1_epi32(four);
#pragma clang loop unroll(full)
            for (int p = 0; p < panels; p++) s[r * panels + p] = _mm512_dpbusd_epi32(s[r * panels + p], x, w[p]);
        }
    }
    for (int p = 0; p < panels; p++) {
        __m512i off = _mm512_mullo_epi32(_mm512_loadu_si512(sums + p * 16), _mm512_set1_epi32(zero));
        __m512 f = _mm512_loadu_ps(by + p * 16);
        for (int r = 0; r < rows; r++)
            _mm512_storeu_ps(c + r * ldc + p * 16, _mm512_mul_ps(_mm512_cvtepi32_ps(_mm512_sub_epi32(s[r * panels + p], off)), f));
    }
}

#define ROWS(R, P) case R: \
    for (; p + P <= panels; p += P) block(R, P, k, a, k * 4, b + p * apart, apart, by + p * 16, sums + p * 16, zero, c + p * 16, ldc); \
    for (; p < panels; p++) block(R, 1, k, a, k * 4, b + p * apart, apart, by + p * 16, sums + p * 16, zero, c + p * 16, ldc); \
    break;

// n rows of k * 4 bytes, times all columns of `b`: panels of 16 columns, in each four rows of the matrix together.
QUICK void hero_tensor_quick(size_t n, size_t k, const uint8_t *a, size_t a_len, const int8_t *b, size_t b_len, size_t apart,
    const float *by, size_t by_len, const int32_t *sums, size_t sums_len, int32_t zero, float *c, size_t c_len, size_t ldc) {
    size_t panels = ldc / 16;
    while (n > 0) {
        size_t now = n < 12 ? n : 12, p = 0;
        switch (now) {
            ROWS(1, 4) ROWS(2, 4) ROWS(3, 4) ROWS(4, 4) ROWS(5, 4) ROWS(6, 4)
            ROWS(7, 2) ROWS(8, 2) ROWS(9, 2) ROWS(10, 2) ROWS(11, 2) ROWS(12, 2)
        }
        n -= now;
        a += now * k * 4;
        c += now * ldc;
    }
}

// Rows of `wide` numbers as u8, each row with zeroes up to `full`.
QUICK void hero_tensor_bytes(const float *x, size_t x_len, size_t wide, float factor, int32_t zero, uint8_t *out, size_t out_len, size_t full) {
    __m512 div = _mm512_set1_ps(factor);
    __m512i add = _mm512_set1_epi32(zero);
    for (size_t r = 0; r < x_len / wide; r++)
        for (size_t i = 0; i < wide; i += 16) {
            __mmask16 m = wide - i >= 16 ? 0xffff : (__mmask16)((1u << (wide - i)) - 1);
            __m512i v = _mm512_cvt_roundps_epi32(_mm512_div_ps(_mm512_maskz_loadu_ps(m, x + r * wide + i), div), _MM_FROUND_TO_NEAREST_INT | _MM_FROUND_NO_EXC);
            v = _mm512_max_epi32(_mm512_add_epi32(v, add), _mm512_setzero_si512());
            _mm_mask_storeu_epi8(out + r * full + i, m, _mm512_cvtusepi32_epi8(v));
        }
}
#else
void hero_tensor_quick(size_t n, size_t k, const uint8_t *a, size_t a_len, const int8_t *b, size_t b_len, size_t apart,
    const float *by, size_t by_len, const int32_t *sums, size_t sums_len, int32_t zero, float *c, size_t c_len, size_t ldc) { __builtin_trap(); }
void hero_tensor_bytes(const float *x, size_t x_len, size_t wide, float factor, int32_t zero, uint8_t *out, size_t out_len, size_t full) { __builtin_trap(); }
#endif
