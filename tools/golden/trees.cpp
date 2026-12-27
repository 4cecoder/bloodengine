// Runs the C++ TreeGen (MIT) and prints what it gives, as Blood tests: the port in engine/trees has to match every value,
// bit for bit. See trees.sh, which builds TreeGen with its libm swapped for be.core's. Long arrays are printed as hashes.
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

#include "mesh.hpp"
#include "plant.hpp"
#include "recipe.hpp"
#include "plant.hpp"

using namespace treegen;

static uint64_t bits(double x) {
  uint64_t b;
  memcpy(&b, &x, 8);
  return b;
}

static uint64_t fnv(uint64_t h, uint32_t w) { return (h ^ w) * 0x100000001b3ull; }

static uint64_t hashFloats(const std::vector<float>& v) {
  uint64_t h = 0xcbf29ce484222325ull;
  for (const float f : v) {
    uint32_t w;
    memcpy(&w, &f, 4);
    h = fnv(h, w);
  }
  return h;
}

static uint64_t hashIndex(const std::vector<uint32_t>& v) {
  uint64_t h = 0xcbf29ce484222325ull;
  for (const uint32_t w : v) h = fnv(h, w);
  return h;
}

static void checkBits(const char* what, double x) { printf("    assert (%s).to_bits() == 0x%016llx\n", what, (unsigned long long)bits(x)); }

static std::string f(double x) {
  char text[64];
  snprintf(text, sizeof text, "%.17g", x);
  std::string s = text;
  if (s.find_first_of(".en") == std::string::npos) s += ".0";
  return s;
}

static void randomTests() {
  printf("test \"random: mulberry32 streams\" {\n");
  for (const double seed : {0.0, 1.0, 334.0, 6132.0, 98.75, 4294967295.0, 87594.0, 2203.0 + 13}) {
    Random r(seed);
    printf("    let r = Rng.seeded(%s)\n", f(seed).c_str());
    for (int i = 0; i < 6; i++) checkBits("r.next()", r());
    r.skip(1000);
    printf("    r.skip(1000)\n");
    checkBits("r.next()", r());
  }
  printf("}\n\n");
}

static void noiseTests() {
  printf("test \"noise: values and wrapping\" {\n");
  for (const double seed : {347.0, 6145.0, 0.0}) {
    Noise n(seed);
    printf("    let n = Noise.new(%s)\n", f(seed).c_str());
    const double pts[][4] = {{0.1, 0.2, 5, 11}, {0.9999, 0.5, 8, 6}, {0.3, 0.77, 17, 15}, {-0.2, 1.3, 5, 5}, {0.5, 0.5, 133, 119}, {0.123, 0.987, 83, 14}};
    for (const auto& p : pts) {
      char text[200];
      snprintf(text, sizeof text, "n.at(%s, %s, %d, %d)", f(p[0]).c_str(), f(p[1]).c_str(), int(p[2]), int(p[3]));
      checkBits(text, n.noise(p[0], p[1], int(p[2]), int(p[3])));
    }
  }
  printf("}\n\n");
}

static void mathTests() {
  printf("test \"exact: sin and cos as V8 has them\" {\n");
  for (const double x : {0.0, 0.3, -0.3, 1.0, 2.5, 5.0 * 0.37 + 1.2, 7.3, -11.1, 100.123, 3.9269908169872414, 1e5 + 0.5}) {
    char text[100];
    snprintf(text, sizeof text, "exact_sin(%s)", f(x).c_str());
    checkBits(text, exact::sin(x));
    snprintf(text, sizeof text, "exact_cos(%s)", f(x).c_str());
    checkBits(text, exact::cos(x));
  }
  printf("}\n\n");

  printf("test \"vec: turned, normalized, colours\" {\n");
  const V3 v{0.3, -1.2, 0.8}, axis = V3{0.2, 1, -0.4}.normalized();
  const V3 t = v.turned(axis, 1.234);
  char text[200];
  snprintf(text, sizeof text, "v3(0.3, -1.2, 0.8).turned(v3(0.2, 1.0, -0.4).normalized(), 1.234)");
  printf("    let t = %s\n", text);
  checkBits("t.x", t.x);
  checkBits("t.y", t.y);
  checkBits("t.z", t.z);
  for (const char* hex : {"#4e752d", "#bdda58", "#e4e0d7", "#163e26", "#ffffff"}) {
    const Colour c(hex);
    printf("    let c = colour_hex(\"%s\")\n", hex);
    checkBits("c.x", c.r);
    checkBits("c.y", c.g);
    checkBits("c.z", c.b);
    const Colour s = c.toSrgb();
    printf("    let s = c.to_srgb()\n");
    checkBits("s.x", s.r);
    checkBits("s.y", s.g);
    checkBits("s.z", s.b);
  }
  printf("}\n\n");

  printf("test \"curve: Catmull-Rom points\" {\n");
  const std::vector<V3> pts{{0, 0, 0}, {0.3, 1.1, 0.2}, {-0.2, 2.3, 0.5}, {0.1, 3.0, -0.4}, {0.5, 4.2, 0.1}};
  printf("    let pts: Vec<V3> = [v3(0.0, 0.0, 0.0), v3(0.3, 1.1, 0.2), v3(-0.2, 2.3, 0.5), v3(0.1, 3.0, -0.4), v3(0.5, 4.2, 0.1)]\n");
  printf("    let c = curve_points(pts, 9)\n");
  const auto curve = Curve(pts).points(9);
  uint64_t h = 0xcbf29ce484222325ull;
  for (const V3& p : curve)
    for (const double c : {p.x, p.y, p.z}) h = fnv(fnv(h, uint32_t(bits(c))), uint32_t(bits(c) >> 32));
  printf("    assert c.len() == %zu\n", curve.size());
  printf("    assert hash_v3(c) == 0x%016llx\n", (unsigned long long)h);
  printf("}\n\n");
}

struct Change {
  const char* name;
  double number;
  const char* word;
};

static void growTest(const char* name, std::vector<Change> changes) {
  Recipe recipe = recipeOf(name);
  std::string label = name, list;
  for (const Change& c : changes) {
    if (c.word) change(recipe, c.name, std::string_view(c.word));
    else change(recipe, c.name, c.number);
    label += std::string(" ") + c.name + "=" + (c.word ? c.word : f(c.number));
    list += std::string(list.empty() ? "" : ", ") + (c.word ? std::string("setting_word(\"") + c.name + "\", \"" + c.word + "\")"
                                                            : std::string("setting(\"") + c.name + "\", " + f(c.number) + ")");
  }
  const Plant plant = grow(recipe);
  printf("test \"grow: %s\" {\n", label.c_str());
  printf("  provide { std.sys.Host } {\n");
  printf("    let settings: [Setting] = [%s]\n", list.c_str());
  printf("    let t = grow_for_test(\"%s\", settings)?\n", name);
  printf("    assert t.parts.len() == %zu\n", plant.size());
  for (size_t i = 0; i < plant.size(); i++) {
    const Mesh& m = plant[i].mesh;
    printf("    assert t.parts[%zu].corners() == %zu\n", i, m.corners());
    printf("    assert t.parts[%zu].index.len() == %zu\n", i, m.index.size());
    printf("    assert hash_f32(t.parts[%zu].positions) == 0x%016llx\n", i, (unsigned long long)hashFloats(m.positions));
    printf("    assert hash_f32(t.parts[%zu].normals) == 0x%016llx\n", i, (unsigned long long)hashFloats(m.normals));
    printf("    assert hash_f32(t.parts[%zu].colours) == 0x%016llx\n", i, (unsigned long long)hashFloats(m.colours));
    printf("    assert hash_f32(t.parts[%zu].uvs) == 0x%016llx\n", i, (unsigned long long)hashFloats(m.uvs));
    printf("    assert hash_u32(t.parts[%zu].index) == 0x%016llx\n", i, (unsigned long long)hashIndex(m.index));
  }
  printf("  }\n}\n\n");
}

static void growTests() {
  const char* const species[] = {"English Oak", "Silver Birch", "Norway Spruce", "Scots Pine"};
  for (const char* name : species) growTest(name, {});
  // Small trees take less time to grow, so the changes are tried on those.
  for (const char* name : species) growTest(name, {{"height", 5, nullptr}, {"seed", 7, nullptr}});
  growTest("English Oak", {{"height", 6, nullptr}, {"density", 0.5, nullptr}});
  growTest("English Oak", {{"height", 6, nullptr}, {"leafSize", 0.3, nullptr}});
  growTest("English Oak", {{"heightMode", 0, "natural"}, {"height", 5, nullptr}});
  growTest("English Oak", {{"height", 6, nullptr}, {"habit", 0, "sapling"}});
  growTest("English Oak", {{"height", 6, nullptr}, {"habit", 0, "old"}});
  growTest("English Oak", {{"height", 6, nullptr}, {"habit", 0, "winter"}});
  growTest("English Oak", {{"height", 6, nullptr}, {"habit", 0, "pruned"}});
  growTest("Silver Birch", {{"height", 6, nullptr}, {"habit", 0, "windswept"}});
  growTest("Norway Spruce", {{"heightMode", 0, "natural"}, {"height", 7, nullptr}});
  growTest("Scots Pine", {{"heightMode", 0, "natural"}, {"height", 8, nullptr}});
  growTest("Scots Pine", {{"height", 6, nullptr}, {"habit", 0, "old"}});
  growTest("Norway Spruce", {{"height", 6, nullptr}, {"leafAge", 0.5, nullptr}});
}

// One line per species: its name, then for each part its corners, indices and one hash of everything. For
// `trees_demo.main check FILE`, which grows the same species and compares.
static void listAll(const char* path) {
  FILE* in = fopen(path, "r");
  char buffer[4096];
  while (in && fgets(buffer, sizeof buffer, in)) {
    std::string name(buffer);
    name = name.substr(0, name.find('\t'));
    if (name.empty() || name[0] == '#') continue;
    const Plant plant = grow(recipeOf(name));
    printf("%s", name.c_str());
    for (const Part& part : plant) {
      const Mesh& m = part.mesh;
      uint64_t h = 0xcbf29ce484222325ull;
      for (const uint64_t x : {hashFloats(m.positions), hashFloats(m.normals), hashFloats(m.colours), hashFloats(m.uvs), hashIndex(m.index)})
        h = (h ^ x) * 0x100000001b3ull;
      printf("\t%zu %zu %016llx", m.corners(), m.index.size(), (unsigned long long)h);
    }
    printf("\n");
  }
}

int main(int argc, char** argv) {
  printf("/// Generated by tools/golden/trees.sh from the C++ TreeGen: never edit by hand.\nnamespace be.trees\n\n");
  const std::string only = argc > 1 ? argv[1] : "";
  if (only == "list" && argc > 2) {
    listAll(argv[2]);
    return 0;
  }
  if (only == "grow") {
    growTests();
    return 0;
  }
  if (only.empty() || only == "basics") {
    randomTests();
    noiseTests();
    mathTests();
  }
  return 0;
}
