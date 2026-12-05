#pragma once
// Monte Carlo annual loss model. C++17 sequential baseline.
// Synthetic inputs are for education, not calibrated security forecasts.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

struct Range { double low, mode, high; };
struct Scenario { std::string name; Range rate, loss; double threshold; };
struct Config {
    std::uint64_t trials=10000, seed=42, batch=1000;
    Scenario scenario{"phishing", {1,3,6}, {10000,30000,100000}, 200000};
    bool csv=false, self_test=false;
    std::string losses_file;
};

void validate_range(const Range& r) {
    if (!std::isfinite(r.low) || !std::isfinite(r.mode) || !std::isfinite(r.high) ||
        r.low < 0 || r.low > r.mode || r.mode > r.high)
        throw std::invalid_argument("Ranges must be finite, nonnegative and ordered low <= mode <= high");
}
void validate(const Config& c) {
    if (c.trials == 0 || c.trials > 10000000)
        throw std::invalid_argument("Trials must be between 1 and 10000000");
    if (c.batch == 0 || c.batch > 10000000)
        throw std::invalid_argument("Batch size must be between 1 and 10000000");
    validate_range(c.scenario.rate); validate_range(c.scenario.loss);
    if (!std::isfinite(c.scenario.threshold) || c.scenario.threshold < 0)
        throw std::invalid_argument("Threshold must be finite and nonnegative");
}
Scenario scenario_named(const std::string& s) {
    if (s=="phishing") return {s,{1,3,6},{10000,30000,100000},200000};
    if (s=="ransomware") return {s,{0.1,0.3,0.8},{100000,500000,2000000},1000000};
    if (s=="dos") return {s,{1,4,8},{5000,20000,80000},200000};
    throw std::invalid_argument("Scenario must be phishing, ransomware or dos");
}
// SplitMix64 mixing to derive deterministic batch seeds. Different seeds alone
// are not proof of statistically independent streams; this is a model limitation.
std::uint64_t mix64(std::uint64_t x) {
    x += 0x9e3779b97f4a7c15ULL;
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}
double triangular(std::mt19937_64& rng, const Range& r) {
    if (r.low == r.high) return r.low;
    const double u=std::generate_canonical<double,53>(rng);
    const double width=r.high-r.low;
    const double split=(r.mode-r.low)/width;
    if (u < split) return r.low + std::sqrt(u*width*(r.mode-r.low));
    return r.high - std::sqrt((1-u)*width*(r.high-r.mode));
}
// This batch kernel can later be mapped onto OpenMP threads or MPI ranks.
void simulate_batch(const Config& c, std::uint64_t batch_id,
                    std::uint64_t begin, std::uint64_t end, double* output) {
    std::mt19937_64 rng(mix64(c.seed + batch_id));
    for (auto i=begin; i<end; ++i) {
        const double rate=triangular(rng,c.scenario.rate);
        int incidents=0;
        if (rate > 0) incidents=std::poisson_distribution<int>(rate)(rng);
        double total=0;
        for (int j=0; j<incidents; ++j) total += triangular(rng,c.scenario.loss);
        output[i-begin]=total;
    }
}
std::vector<double> simulate(const Config& c) {
    validate(c);
    std::vector<double> values(c.trials);
    std::uint64_t id=0;
    for (std::uint64_t begin=0; begin<c.trials; begin+=c.batch, ++id) {
        const auto end=std::min(c.trials,begin+c.batch);
        simulate_batch(c,id,begin,end,values.data()+begin);
    }
    return values;
}
struct Stats { double mean, median, p95, exceedance, mean_se; };
Stats summarize(const std::vector<double>& v,double threshold) {
    long double sum=0, squared=0;
    std::size_t exceeding=0;
    for (double x:v) { sum+=x; if (x>threshold) ++exceeding; }
    const double mean=static_cast<double>(sum/v.size());
    for (double x:v) { const long double d=x-mean; squared+=d*d; }
    std::vector<double> sorted=v;
    std::sort(sorted.begin(),sorted.end());
    auto quantile=[&](double q) {
        const double position=q*(sorted.size()-1);
        const auto lo=static_cast<std::size_t>(std::floor(position));
        const auto hi=static_cast<std::size_t>(std::ceil(position));
        return sorted[lo]+(position-lo)*(sorted[hi]-sorted[lo]);
    };
    const double se=v.size()>1 ? std::sqrt(static_cast<double>(squared/(v.size()-1)/v.size())) : 0;
    return {mean,quantile(0.5),quantile(0.95),double(exceeding)/v.size(),se};
}
void require(bool b,const char* message) { if (!b) throw std::runtime_error(message); }
void self_test() {
    Config c; c.trials=2501;
    const auto a=simulate(c),b=simulate(c);
    require(a==b,"Fixed-seed reproducibility failed");
    c.trials=3000;
    const auto longer=simulate(c);
    require(std::equal(a.begin(),a.end(),longer.begin()),"Remainder/prefix check failed");
    c.trials=2501;
    std::vector<double> reverse(c.trials);
    for (int id=2;id>=0;--id) {
        const auto begin=std::uint64_t(id)*c.batch;
        simulate_batch(c,id,begin,std::min(c.trials,begin+c.batch),reverse.data()+begin);
    }
    require(a==reverse,"Batch execution-order independence failed");
    ++c.seed; require(a!=simulate(c),"Different seeds produced identical samples");
    c.scenario.rate={0,0,0};
    const auto zero=simulate(c);
    require(std::all_of(zero.begin(),zero.end(),[](double x){return x==0;}),"Zero rate failed");
    c.scenario.rate={2,2,2}; c.scenario.loss={0,0,0};
    require(summarize(simulate(c),1).mean==0,"Zero loss failed");
    c.trials=1; c.batch=1000;
    require(simulate(c).size()==1,"Single trial / large batch failed");
    const auto known=summarize({0,10,20,30},10);
    require(known.mean==15 && known.median==15 && std::abs(known.p95-28.5)<1e-12 && known.exceedance==0.5,
            "Known summary or strict threshold check failed");
    bool rejected=false; c.batch=0;
    try { simulate(c); } catch(const std::invalid_argument&) { rejected=true; }
    require(rejected,"Zero batch was accepted");
    rejected=false;
    try { validate_range({2,1,3}); } catch(const std::invalid_argument&) { rejected=true; }
    require(rejected,"Invalid range was accepted");
    // Compound Poisson: E[L] = lambda * E[X]. Allow six estimated standard errors.
    c=Config{}; c.trials=200000; c.scenario.rate={2,2,2};
    c.scenario.loss={10000,20000,30000};
    const auto st=summarize(simulate(c),0);
    require(std::abs(st.mean-40000)<=6*st.mean_se,"Analytical mean check failed");
    std::cout << "PASS: 11 checks (reproducibility, partial batch, batch order, seeds, zero rate, "
                 "zero loss, single trial, summaries, invalid batch, invalid range, analytical mean).\n";
}
std::uint64_t parse_integer(const std::string& s) {
    if (s.empty() || s.find_first_not_of("0123456789")!=std::string::npos)
        throw std::invalid_argument("Expected an unsigned integer, got: "+s);
    return std::stoull(s);
}
