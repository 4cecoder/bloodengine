// Writes the species data of the Blood tree grower from the tables of the C++ TreeGen (MIT): one line per species that
// the Blood code can grow exactly, and one line with a reason for each that it cannot. Linked with the objects that
// tools/golden/trees.sh builds. See tools/trees/build.sh.
#include <cmath>
#include <cstdio>
#include <set>
#include <string>
#include <vector>

#define private public
#include "trees/foliage.hpp"
#include "trees/kind.hpp"
#undef private
#include "trees/bark.hpp"
#include "trees/bark_patterns.hpp"
#include "trees/native_leaf.hpp"
#include "trees/condition.hpp"
#include "trees/cut_wood.hpp"
#include "trees/leaves.hpp"
#include "recipe.hpp"
#include "table.hpp"

using namespace treegen;

namespace {

const char* const numbers[] = {"seed", "height", "radius", "lean", "bend", "spread", "lift", "twist", "droop", "curveRes", "ringRes",
                               "trunkNoise", "trunkNoiseScale", "trunkSmooth", "flare", "surfaceRoots", "irregularity", "branches",
                               "forks", "start", "tipRadius", "density", "leafSize", "variation", "whorlSize", "leafSpacing",
                               "leafCurl", "leafTwist", "leafFold", "leafCup", "leafAge", "autumn", "organDensity", "organSize",
                               "barkScale", "weathering", "scars", "grooveScale", "grooveDepth", "grainLean", "peelLift",
                               "peelAmount", "barkTransition", "twigSmooth"};
const char* const words[] = {"heightMode", "habit", "shape", "leaf", "tips", "leafForm", "margin", "arrangement", "leafSource",
                             "autumnColour", "organ", "bark", "youngBark", "barkType", "barkSource"};

struct Refused {
  std::string why;
};

std::string number(double x) {
  char buffer[64];
  snprintf(buffer, sizeof buffer, "%.17g", x);
  return buffer;
}

bool one(std::string_view word, std::initializer_list<std::string_view> list) {
  for (const auto& w : list) if (w == word) return true;
  return false;
}

// What Kind flags the Blood code knows. Any other that is set refuses the species.
std::string kindFlags(const Kind& k) {
  const std::pair<const char*, bool> others[] = {
      {"palm", k.palm}, {"fan_palm", k.fan_palm}, {"date", k.date}, {"desert_date", k.desert_date}, {"wax_palm", k.wax_palm},
      {"royal", k.royal}, {"acai", k.acai}, {"doum", k.doum}, {"windmill", k.windmill}, {"washingtonia", k.washingtonia},
      {"wine", k.wine}, {"traveller", k.traveller}, {"fern", k.fern}, {"silver_fern", k.silver_fern}, {"coconut", k.coconut},
      {"joshua", k.joshua}, {"cabbage", k.cabbage}, {"quiver", k.quiver}, {"dragon", k.dragon}, {"larch", k.larch},
      {"dawn", k.dawn}, {"giant", k.giant}, {"redwood", k.redwood}, {"bald", k.bald}, {"bristle", k.bristle}, {"swiss", k.swiss},
      {"patula", k.patula}, {"jack", k.jack}, {"white_pine", k.white_pine}, {"black_pine", k.black_pine}, {"deodar", k.deodar},
      {"cedar", k.cedar}, {"stone", k.stone}, {"norfolk", k.norfolk}, {"parana", k.parana}, {"puzzle", k.puzzle}, {"kauri", k.kauri},
      {"yellowwood", k.yellowwood}, {"yew", k.yew}, {"cypress", k.cypress}, {"birch", k.birch}, {"paper_birch", k.paper_birch},
      {"river_birch", k.river_birch}, {"himalayan", k.himalayan}, {"mountain_birch", k.mountain_birch}, {"alder", k.alder},
      {"willow", k.willow}, {"ghaf", k.ghaf}, {"gum", k.gum}, {"snow", k.snow}, {"rainbow", k.rainbow}, {"olive", k.olive},
      {"cork", k.cork}, {"fig", k.fig}, {"marula", k.marula}, {"floss", k.floss}, {"baobab", k.baobab}, {"grandidier", k.grandidier},
      {"banyan", k.banyan}, {"poinciana", k.poinciana}, {"umbrella", k.umbrella}, {"kapok", k.kapok}, {"tualang", k.tualang},
      {"brazil", k.brazil}, {"guanacaste", k.guanacaste}, {"mangrove", k.mangrove}, {"loop_root", k.loop_root},
      {"grey_mangrove", k.grey_mangrove}, {"redbud", k.redbud}, {"chain", k.chain}, {"pohutukawa", k.pohutukawa}, {"palo", k.palo},
      {"silk", k.silk}, {"fever", k.fever}, {"andean", k.andean}, {"quadrijuga", k.quadrijuga}, {"rhodo", k.rhodo},
      {"sea_grape", k.sea_grape}, {"argan", k.argan}, {"apple", k.apple}, {"orange", k.orange}, {"lenga", k.lenga},
      {"babul", k.babul}, {"jujube", k.jujube}, {"hingot", k.hingot}, {"tingle", k.tingle}, {"boab", k.boab}, {"zigzag", k.zigzag},
      {"layered", k.layered}, {"pillared", k.pillared}, {"stilts", k.stilts}, {"is_woody", k.is_woody}, {"has_canes", k.has_canes}};
  for (const auto& [name, set] : others)
    if (set) throw Refused{std::string("needs the growth code for ") + name + ", which is not ported"};
  if (k.plank > 0) throw Refused{"has buttresses, which are not ported"};
  if (k.leaders) throw Refused{"has several leaders (scaffold), which is not ported"};
  if (k.bush) throw Refused{"is a shrub, which is not ported"};
  if (k.feather || k.coast) throw Refused{"is a palm or fern or coastal tree, which is not ported"};
  std::string flags;
  const auto add = [&](const char* name, bool set) { if (set) flags += (flags.empty() ? "" : ",") + std::string(name); };
  add("oak", k.oak); add("silver_birch", k.silver_birch); add("spruce", k.spruce); add("aspen", k.aspen); add("ginkgo", k.ginkgo);
  add("tulip", k.tulip); add("beech", k.beech); add("domed", k.domed); add("grounded", k.is_grounded);
  return flags;
}

struct NativeBark {
  std::string_view species, type;
};
// The table of bark_patterns.cpp: which species have patterns of their own on their type of bark.
constexpr NativeBark native_barks[] = {
    {"European Beech", "smooth"}, {"American Beech", "smooth"}, {"European Hornbeam", "smooth"},
    {"African Baobab", "smooth"}, {"Grandidier’s Baobab", "smooth"}, {"Indian Banyan", "smooth"},
    {"Moreton Bay Fig", "smooth"}, {"Sacred Fig", "smooth"}, {"Silk Floss Tree", "smooth"},
    {"Blue Palo Verde", "smooth"}, {"Fever Tree", "smooth"}, {"Common Box", "smooth"}, {"Sugar Maple", "shaggy"},
    {"Silver Maple", "shaggy"}, {"Red Maple", "lenticel"}, {"Japanese Maple", "lenticel"},
    {"Tibetan Cherry", "satin"}, {"Striped Maple", "satin"}, {"Red Snakebark Maple", "fibrous"},
    {"Sweet Chestnut", "reticulate"},
    {"American Elm", "reticulate"}, {"Black Walnut", "reticulate"}, {"Northern Red Oak", "reticulate"},
    {"Weeping Willow", "reticulate"}, {"Eastern Cottonwood", "diamond"}, {"Small-leaved Lime", "diamond"},
    {"Golden Ash", "diamond"}, {"Loop-root Mangrove", "box"}, {"Fiddle-leaf Fig", "fine"}, {"Lancewood", "fine"},
    {"Lilly Pilly", "fine"}, {"Sweet Orange", "fine"}, {"Tawa", "fine"}, {"Apricot Tree", "furrowed"},
    {"Chilean Firebush", "fine"},
    {"Golden Wattle", "fine"}, {"Golden Chain Tree", "fine"}, {"Persian Silk Tree", "fine"}, {"Tualang", "fine"},
    {"Silver Birch", "paper"}, {"Paper Birch", "paper"}, {"River Birch", "paper"}, {"Mountain Birch", "paper"},
    {"Himalayan Birch", "scroll"}, {"Quaking Aspen", "lenticel"}, {"Ginkgo", "reticulate"},
    {"Norway Spruce", "scaly"}, {"Black Spruce", "scaly"}, {"Norfolk Island Pine", "scaly"}, {"Paraná Pine", "scaly"},
    {"Sitka Spruce", "scaly"}, {"West Himalayan Spruce", "scaly"}, {"Wollemi Pine", "scaly"}, {"Bunya Pine", "scaly"},
    {"Mountain Pine", "scaly"}, {"White Spruce", "scaly"}, {"Red Spruce", "scaly"}, {"Engelmann Spruce", "scaly"},
    {"Serbian Spruce", "scaly"}, {"Oriental Spruce", "scaly"}, {"Blue Spruce", "scaly"}, {"European Larch", "scaly"},
    {"Japanese Larch", "scaly"}, {"Tamarack", "scaly"}, {"Western Redcedar", "fibrous"},
    {"Douglas Fir", "furrowed"}, {"Aleppo Pine", "plate"}, {"Bald Cypress", "fibrous"}, {"Dawn Redwood", "fibrous"},
    {"Coast Redwood", "fibrous"}, {"Giant Sequoia", "fibrous"},
};

struct Fracture {
  std::string_view name;
  int across, along, forks;
  double width, checks, rough;
};
constexpr Fracture fractures[] = {
    {"Douglas Fir", 10, 3, 26, 0.29, 0.16, 1.18}, {"Aleppo Pine", 11, 5, 28, 0.2, 0.66, 1.05},
    {"Apricot Tree", 15, 9, 23, 0.23, 0.85, 1.0}, {"furrowed", 18, 5, 32, 0.235, 0.24, 0.83},
    {"reticulate", 16, 6, 23, 0.245, 0.28, 0.93}, {"diamond", 13, 5, 16, 0.29, 0.24, 0.83},
    {"plate", 14, 7, 32, 0.235, 0.88, 1.22},      {"block", 10, 7, 23, 0.235, 0.91, 1.22},
    {"cork", 13, 5, 32, 0.29, 0.64, 1.8},         {"shaggy", 17, 3, 34, 0.19, 0.24, 0.83},
};

// Which pattern of bark the relief of the trunk follows, as `woodyBark` picks it.
std::string barkSpec(const Recipe& r) {
  const Recipe bark = barkSettings(r);
  if (bark.bark_type != r.bark_type || bark.species != r.species || bark.groove_scale != r.groove_scale ||
      bark.groove_depth != r.groove_depth || bark.grain_lean != r.grain_lean)
    throw Refused{"takes its bark from another species"};
  const std::string_view type = bark.bark_type, species = bark.species;
  const bool coarse = one(type, {"furrowed", "plate", "ironbark", "stringybark", "box", "block", "diamond", "cork", "shaggy",
                                 "reticulate", "fibrous", "scaly"});
  if (tables::evergreens(species).is("barkType", r.bark_type)) throw Refused{"has evergreen bark, which is not ported"};
  if (!coarse) return "";
  if (gumSkin(type, species)) throw Refused{"has the shedding bark of a gum, which is not ported"};
  Noise noise(1);
  const BarkKind kind{type, species, bark.groove_scale, bark.groove_depth, bark.seed};
  if (evergreenBark(kind, noise) || sheetBark(kind, noise) || flakeBark(kind, noise) || caneBark(kind, noise))
    throw Refused{"has bark in sheets, flakes or canes, which is not ported"};
  if ((type == "cork" && (species == "Operculicarya pachypus" || species == "Hackberry")) ||
      (type == "shaggy" && (species == "Shagbark Hickory" || species == "Shellbark Hickory")) ||
      (type == "block" && one(species, {"Tamboti", "American Persimmon", "Red Bloodwood", "Marri"})))
    throw Refused{"has a bark pattern of its own, which is not ported"};
  bool is_native = false;
  for (const auto& n : native_barks) if (n.species == species && n.type == type) is_native = true;
  const Fracture* usual = nullptr;
  for (const auto& f : fractures) if (f.name == type) usual = &f;
  if (usual) {
    const std::string_view pattern = is_native ? species : type;
    const Fracture* own = nullptr;
    for (const auto& f : fractures) if (f.name == pattern) own = &f;
    if (type == "cork" && one(species, {"Knob Thorn", "Small Knobwood", "Sacred Coral Tree"})) throw Refused{"has thorns on its bark, which are not ported"};
    const Fracture& use = own ? *own : *usual;
    const bool special = pattern == "Ginkgo" || pattern == "Northern Red Oak" || pattern == "Douglas Fir";
    return "split " + std::to_string(use.across) + " " + std::to_string(use.along) + " " + std::to_string(use.forks) + " " +
           number(use.width) + " " + number(use.checks) + " " + number(use.rough) + " " + (special ? std::string(pattern) : "-");
  }
  if (is_native) {
    if (tables::broadleaves(species)) throw Refused{"has native bark of a broadleaved tree, which is not ported"};
    if (one(species, {"Striped Maple", "Red Snakebark Maple", "Western Redcedar", "Quaking Aspen", "Wollemi Pine", "Tamarack"}) ||
        species.ends_with(" Birch") || species.ends_with(" Larch") || type == "fibrous")
      throw Refused{"has bark with a pattern that is not ported"};
    return "spruce";
  }
  if (one(type, {"ironbark", "box", "stringybark", "fibrous"})) throw Refused{"has fibrous bark, which is not ported"};
  if (type == "scaly") return "scaly";
  throw Refused{"has bark that is not ported"};
}

const char* const named[] = {"Black Cherry", "Sassafras", "Cannonball Tree", "Andean Oak", "Tawa", "Mango", "Black Tupelo",
                             "Sweetgum", "Southern Magnolia", "Tamarack", "Rimu", "Western Redcedar", "Alaska Yellow Cedar",
                             "Water Tupelo", "Cavanillesia platanifolia", "Kōtukutuku", "Trumpet Tree", "Annona crassiflora",
                             "Sweet Cherry Tree", "Monterey Cypress", "Sandbox Tree", "Knob Thorn", "Small Knobwood",
                             "Sacred Coral Tree", "Ceiba insignis", "Peach Palm", "Bactris major", "Iriartea deltoidea"};

std::string line(const std::string& name, const Recipe& r) {
  if (!plantKind(name).empty()) throw Refused{"is not a tree"};
  for (const char* n : named) if (name == n) throw Refused{"has growth code of its own for this species, which is not ported"};
  if (name.find("Hemlock") != name.npos || name.find("Alaska Yellow") != name.npos) throw Refused{"has a nodding leader, which is not ported"};
  if (!r.asset.empty()) throw Refused{"is drawn from a model"};
  if (tables::shrubs(name) || tables::scaffolds(name) || tables::fronds(name)) throw Refused{"has a crown of shrub, scaffold or fronds, which is not ported"};
  if (tables::tree_flowers(name) || tables::tree_fruit(name)) throw Refused{"has flowers or fruit with a shape of their own, which is not ported"};
  if (!one(r.organ, {"native", "none"})) throw Refused{"has organ " + r.organ + ", which is not ported"};
  if (r.tip_radius > 0.1 || isLopped(r.habit)) throw Refused{"has open cut ends, which are not ported"};
  if (!one(r.habit, {"", "natural"})) throw Refused{"has a habit by default that is not ported"};
  if (r.autumn != 0) throw Refused{"has autumn colours by default, which are not ported"};
  if (!one(r.leaf_source, {"", "native"}) && r.leaf_source != name) throw Refused{"borrows the leaves of " + r.leaf_source};
  const Kind kind(r);
  const std::string flags = kindFlags(kind);
  std::string out = name;
  if (kind.crown) {
    const CrownForm& c = *kind.crown;
    if (!c.bole.empty() || c.buttress > 0 || c.curtain > 0 || c.sag > 0 || c.stems > 0 || c.ropes > 0 || c.rosette || c.tuft || c.parasol ||
        !c.draw.empty())
      throw Refused{"has a crown form that is not ported"};
    if (c.widths.size() < 2 || c.stem <= 0) throw Refused{"has a crown without widths"};
    out += "\tc.stem=" + number(c.stem) + "\tc.arch=" + number(c.arch) + "\tc.forkLift=" + number(c.fork_lift) + "\tc.lowerDrop=" + number(c.lower_drop) +
           "\tc.tiers=" + std::to_string(c.tiers) + "\tc.flat=" + number(c.flat) + "\tc.plates=" + number(c.plates) +
           "\tc.bladeRows.0=" + std::to_string(c.blade_rows[0]) + "\tc.bladeRows.1=" + std::to_string(c.blade_rows[1]) +
           "\tc.spire=" + (c.is_spire ? "1" : "0") + "\tc.domed=" + (c.is_domed ? "1" : "0") + "\tc.pointed=" + (c.is_pointed ? "1" : "0");
    if (c.dome) out += "\tc.dome=" + number(*c.dome);
    if (c.fork_start) out += "\tc.forkStart=" + number(*c.fork_start);
    for (size_t i = 0; i < c.widths.size(); i++) out += "\tc.widths." + std::to_string(i) + "=" + number(c.widths[i]);
  }
  if (kind.broadleaf) {
    const BroadleafForm& b = *kind.broadleaf;
    out += "\tb.lower=" + number(b.lower) + "\tb.upper=" + number(b.upper) + "\tb.fork=" + number(b.fork) + "\tb.tip=" + number(b.tip);
  }
  // The foliage as it is made for the usual recipe of the species, with full-grown leaves.
  Recipe base = r;
  base.leaf_age = 1;
  Noise noise(r.seed + 13);
  const Foliage fo(base, kind, noise, HeightResponse{}, base.leaf_size);
  const std::pair<const char*, bool> organs[] = {
      {"flowers with a design of their own", fo.blossoms != nullptr}, {"its own organs", fo.has_own_organ_}, {"mixed flowers and leaves", fo.is_mixed},
      {"fruit", fo.is_fruit}, {"plumes", fo.has_plumes}, {"curved fans", fo.has_curved_fans}, {"blooms", fo.is_bloom_},
      {"a flower shape", fo.has_flower_shape_}, {"a picture of organs", fo.has_organ_atlas_}, {"axillary flowers", fo.is_axillary_},
      {"gum leaves", fo.is_gum_}, {"paddle leaves", fo.is_paddle}, {"a spray of gum leaves", fo.gum_scale != 0 && !fo.profile.twigs}, {"gum leaves of its own length", bool(fo.adult_gum_length)}};
  for (const auto& [what, set] : organs)
    if (set) throw Refused{std::string("has ") + what + ", which is not ported"};
  if (std::isnan(fo.width) || nativeLeaf(base)) throw Refused{"has a leaf shape that is not ported"};
  if (fo.profile.branchlet || fo.profile.sprig || (fo.profile.spray && !fo.profile.twigs)) throw Refused{"has shoots of cords, scales or sprays, which are not ported"};
  if (kind.spruce && !fo.profile.spruce && kind.crown && !kind.crown->is_spire) throw Refused{"conifer without needle shoots"};
  const LeafProfile& lp = fo.profile;
  out += "\tl.width=" + number(fo.width) + "\tl.dense=" + number(lp.dense) + "\tl.upright=" + number(lp.upright) + "\tl.turned=" + std::to_string(lp.turned) +
         "\tl.juvenile=" + (lp.juvenile ? "1" : "0") + "\tl.lengthScale=" + number(lp.lengthScale.value_or(1)) + "\tl.tipSpray=" + (lp.tipSpray ? "1" : "0") +
         "\tl.native=" + (fo.has_native_boughs ? "1" : "0");
  if (fo.gum_scale != 0)
    out += "\tl.gumScale=" + number(fo.gum_scale) + "\tl.sprayShare=" + number(fo.spray_share_) + "\tl.span=" + number(lp.spray ? lp.spray->span : 0) +
           "\tl.twigs=" + number(lp.twigs.value_or(1));
  if (lp.sunTile) out += "\tl.sunTile=" + number(*lp.sunTile);
  if (const Shoot* s = lp.conifer()) {
    out += std::string("\tl.shoot='") + (lp.spruce ? "spruce" : "pine") + "\tl.scale=" + number(s->scale) + "\tl.aspect=" + number(s->aspect) +
           "\tl.burst=" + (s->burst ? "1" : "0") + "\tl.weep=" + number(s->weep);
  }
  if (!flags.empty()) out += "\tk='" + flags;
  const std::string spec = barkSpec(r);
  if (!spec.empty()) out += "\tbark='" + spec;
  const Recipe defaults;
  for (const char* n : numbers) {
    const auto value = numberOf(r, n), usual = numberOf(defaults, n);
    if (value && (!usual || *value != *usual)) out += std::string("\tr.") + n + "=" + number(*value);
  }
  for (const char* n : words) {
    const std::string* value = textOf(r, n);
    const std::string* usual = textOf(defaults, n);
    if (value && !value->empty() && (!usual || *value != *usual)) out += std::string("\tr.") + n + "='" + *value;
  }
  return out;
}

}  // namespace

int main(int argc, char** argv) {
  if (argc < 3) {
    fprintf(stderr, "usage: dump species.betrees refused.betrees\n");
    return 1;
  }
  FILE* good = fopen(argv[1], "w");
  FILE* bad = fopen(argv[2], "w");
  fprintf(good, "# Species that the Blood tree grower makes. One per line, cells separated by tabs. Made by tools/trees/build.sh from TreeGen (MIT): never edit by hand.\n");
  fprintf(bad, "# Species that it refuses, with the reason. Made by tools/trees/build.sh.\n");
  int count = 0, refused = 0;
  std::set<std::string> reasons;
  for (const std::string_view name : tables::species()) {
    if (name == "woody") continue;
    try {
      const Recipe r = recipeOf(name);
      fprintf(good, "%s\n", line(std::string(name), r).c_str());
      count++;
    } catch (const Refused& why) {
      fprintf(bad, "%s\t%s\n", std::string(name).c_str(), why.why.c_str());
      refused++;
    } catch (const std::exception& e) {
      fprintf(bad, "%s\tcannot be read: %s\n", std::string(name).c_str(), e.what());
      refused++;
    }
  }
  fclose(good);
  fclose(bad);
  fprintf(stderr, "%d species, %d refused\n", count, refused);
  return 0;
}
