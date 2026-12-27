// Force-included into every TreeGen source file by trees.sh. It swaps the platform's sin, cos, pow, exp, atan2, log, tan,
// asin, acos, log2 and exp2 for Cheetah's portable ones (musl's fdlibm, the same code as be.core), and hypot for
// sqrt(x*x + y*y), so that the golden values do not depend on the machine they were made on.
#pragma once
#include <algorithm>
#include <array>
#include <bit>
#include <charconv>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <future>
#include <initializer_list>
#include <limits>
#include <map>
#include <memory>
#include <numbers>
#include <optional>
#include <span>
#include <string>
#include <string_view>
#include <unordered_map>
#include <utility>
#include <variant>
#include <vector>

extern "C" {
double purr_sin_d(double);
double purr_cos_d(double);
double purr_tan_d(double);
double purr_asin_d(double);
double purr_acos_d(double);
double purr_atan_d(double);
double purr_atan2_d(double, double);
double purr_exp_d(double);
double purr_exp2_d(double);
double purr_log_d(double);
double purr_log2_d(double);
double purr_pow_d(double, double);
}
namespace std {
inline double purr_sin_d(double x) { return ::purr_sin_d(x); }
inline double purr_cos_d(double x) { return ::purr_cos_d(x); }
inline double purr_tan_d(double x) { return ::purr_tan_d(x); }
inline double purr_asin_d(double x) { return ::purr_asin_d(x); }
inline double purr_acos_d(double x) { return ::purr_acos_d(x); }
inline double purr_atan_d(double x) { return ::purr_atan_d(x); }
inline double purr_atan2_d(double y, double x) { return ::purr_atan2_d(y, x); }
inline double purr_exp_d(double x) { return ::purr_exp_d(x); }
inline double purr_exp2_d(double x) { return ::purr_exp2_d(x); }
inline double purr_log_d(double x) { return ::purr_log_d(x); }
inline double purr_log2_d(double x) { return ::purr_log2_d(x); }
inline double purr_pow_d(double x, double y) { return ::purr_pow_d(x, y); }
inline double purr_hypot_d(double x, double y) { return sqrt(x * x + y * y); }
inline double purr_hypot_d(double x, double y, double z) { return sqrt(x * x + y * y + z * z); }
}
#define sin purr_sin_d
#define cos purr_cos_d
#define tan purr_tan_d
#define asin purr_asin_d
#define acos purr_acos_d
#define atan purr_atan_d
#define atan2 purr_atan2_d
#define exp purr_exp_d
#define exp2 purr_exp2_d
#define log purr_log_d
#define log2 purr_log2_d
#define pow purr_pow_d
#define hypot purr_hypot_d
