#pragma once
#define OMPI_SKIP_MPICXX 1
#define MPICH_SKIP_MPICXX 1
#include <mpi.h>
#include "model.hpp"
#ifdef MONTE_CARLO_HYBRID
#include <omp.h>
#endif

struct DistributedResult {
    std::vector<double> values; // Global array exists only on rank 0.
    double seconds;
    int actual_threads;
};

DistributedResult simulate_distributed(const Config& c, int threads, int rank, int ranks) {
    MPI_Barrier(MPI_COMM_WORLD);
    const double start=MPI_Wtime();
    validate(c);
    const std::uint64_t batches=(c.trials+c.batch-1)/c.batch;
    const auto first=batches*static_cast<std::uint64_t>(rank)/ranks;
    const auto last=batches*static_cast<std::uint64_t>(rank+1)/ranks;
    const auto begin=std::min(first*c.batch,c.trials);
    const auto end=std::min(last*c.batch,c.trials);
    std::vector<double> local(end-begin), global;
    std::vector<int> counts, offsets;
    if(rank==0) {
        global.resize(c.trials);
        counts.resize(ranks); offsets.resize(ranks);
        for(int r=0;r<ranks;++r) {
            const auto lo=std::min((batches*r/ranks)*c.batch,c.trials);
            const auto hi=std::min((batches*(r+1)/ranks)*c.batch,c.trials);
            counts[r]=static_cast<int>(hi-lo);
            offsets[r]=static_cast<int>(lo);
        }
    }
    int actual=1;
#ifdef MONTE_CARLO_HYBRID
    omp_set_dynamic(0);
    #pragma omp parallel num_threads(threads) default(none) shared(c,local,first,last,begin,actual)
    {
        #pragma omp single
        actual=omp_get_num_threads();
        #pragma omp for schedule(static)
        for(std::int64_t b=static_cast<std::int64_t>(first);b<static_cast<std::int64_t>(last);++b) {
            const auto id=static_cast<std::uint64_t>(b), lo=id*c.batch;
            simulate_batch(c,id,lo,std::min(lo+c.batch,c.trials),local.data()+(lo-begin));
        }
    }
#else
    (void)threads;
    for(auto b=first;b<last;++b) {
        const auto lo=b*c.batch;
        simulate_batch(c,b,lo,std::min(lo+c.batch,c.trials),local.data()+(lo-begin));
    }
#endif
    MPI_Gatherv(local.data(),static_cast<int>(local.size()),MPI_DOUBLE,
                rank==0?global.data():nullptr,rank==0?counts.data():nullptr,
                rank==0?offsets.data():nullptr,MPI_DOUBLE,0,MPI_COMM_WORLD);
    const double local_seconds=MPI_Wtime()-start;
    double elapsed=0;
    int least=0,most=0;
    MPI_Allreduce(&local_seconds,&elapsed,1,MPI_DOUBLE,MPI_MAX,MPI_COMM_WORLD);
    MPI_Allreduce(&actual,&least,1,MPI_INT,MPI_MIN,MPI_COMM_WORLD);
    MPI_Allreduce(&actual,&most,1,MPI_INT,MPI_MAX,MPI_COMM_WORLD);
    if(least!=threads || most!=threads)
        throw std::runtime_error("Actual per-rank thread count differs from requested count");
    return {std::move(global),elapsed,actual};
}

void distributed_self_test(int threads,int rank,int ranks) {
    for(int test=0;test<5;++test) {
        Config c;c.trials=2501;
        if(test==1)c.scenario.rate={0,0,0};
        if(test==2)c.scenario.loss={0,0,0};
        if(test==3)c.trials=1;
        if(test==4){c.batch=127;c.seed=7;}
        auto result=simulate_distributed(c,threads,rank,ranks);
        int ok=1;
        if(rank==0)ok=(result.values==simulate(c));
        MPI_Bcast(&ok,1,MPI_INT,0,MPI_COMM_WORLD);
        require(ok==1,"Distributed samples differ from sequential samples");
    }
    if(rank==0)std::cout<<"PASS: 5 distributed edge cases with "<<ranks<<" ranks and "<<threads<<" threads/rank.\n";
}
