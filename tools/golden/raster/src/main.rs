//! Runs VROOOM's own crates on seeded random input and prints a hash per section: `name 0xhash`.
//! tools/golden/raster.sh turns the lines into engine/raster/golden_tests.blood.

mod gen;
mod s1;
mod s2;
mod s3;
mod tables;

fn main() {
    if std::env::args().nth(1).as_deref() == Some("tables") {
        return tables::print();
    }
    let mut out: Vec<(String, u64)> = Vec::new();
    s1::fixed(&mut out);
    s1::setup(&mut out);
    s1::clip(&mut out);
    s1::cover(&mut out);
    s1::depth(&mut out);
    s1::interp(&mut out);
    s1::hiz(&mut out);
    s2::rop(&mut out);
    s2::msaa(&mut out);
    s2::compare(&mut out);
    s3::bc(&mut out);
    s3::tex(&mut out);
    s3::spread();
    for (name, h) in out {
        println!("{name} {h:#018x}");
    }
}
