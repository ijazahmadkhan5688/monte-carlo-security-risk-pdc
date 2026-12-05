#pragma once
#include <omp.h>

std::vector<double> simulate_openmp(const Config& c, int threads, int& actual) {
    validate(c);
    if (threads < 1 || threads > 256)
        throw std::invalid_argument("Threads must be between 1 and 256");
    std::vector<double> values(c.trials);
    const auto batches=static_cast<std::int64_t>((c.trials+c.batch-1)/c.batch);
    omp_set_dynamic(0);
    // Each iteration owns a batch-local generator and a disjoint output slice.
    #pragma omp parallel num_threads(threads) default(none) shared(c,values,actual,batches)
    {
        #pragma omp single
        actual=omp_get_num_threads();
        #pragma omp for schedule(static)
        for (std::int64_t b=0; b<batches; ++b) {
            const auto id=static_cast<std::uint64_t>(b);
            const auto begin=id*c.batch;
            simulate_batch(c,id,begin,std::min(c.trials,begin+c.batch),values.data()+begin);
        }
    } // The team has finished before serial statistics are computed.
    return values;
}

void openmp_self_test(int threads) {
    Config c; c.trials=2501;
    int actual=0;
    require(simulate(c)==simulate_openmp(c,threads,actual),"Parallel partial-batch mismatch");
    require(actual==threads,"OpenMP runtime did not supply requested threads");
    c.scenario.rate={0,0,0};
    require(simulate(c)==simulate_openmp(c,threads,actual),"Parallel zero-rate mismatch");
    c.scenario.rate={2,2,2}; c.scenario.loss={0,0,0};
    require(simulate(c)==simulate_openmp(c,threads,actual),"Parallel zero-loss mismatch");
    c=Config{}; c.trials=1;
    require(simulate(c)==simulate_openmp(c,threads,actual),"Parallel single-trial mismatch");
    std::cout << "PASS: OpenMP edge cases and exact sample equality with " << actual << " threads.\n";
}
