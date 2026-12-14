#pragma once
int main(int argc,char** argv) {
    int provided=0,rank=0,ranks=0;
    MPI_Init_thread(&argc,&argv,MPI_THREAD_FUNNELED,&provided);
    MPI_Comm_rank(MPI_COMM_WORLD,&rank);
    MPI_Comm_size(MPI_COMM_WORLD,&ranks);
    try {
        if(provided<MPI_THREAD_FUNNELED)throw std::runtime_error("MPI_THREAD_FUNNELED is unavailable");
        Config c;int threads=1,status=0;
        // Rank 0 owns parsing, output paths and scenario selection.
        if(rank==0) {
            try {
                for(int i=1;i<argc;++i) {
                    const std::string arg=argv[i];
                    if(arg=="--csv")c.csv=true;
                    else if(arg=="--self-test")c.self_test=true;
                    else if(arg=="--help") {status=2;break;}
                    else {
                        if(i+1>=argc)throw std::invalid_argument("Missing value for "+arg);
                        const std::string value=argv[++i];
                        if(arg=="--trials")c.trials=parse_integer(value);
                        else if(arg=="--seed")c.seed=parse_integer(value);
                        else if(arg=="--batch-size")c.batch=parse_integer(value);
                        else if(arg=="--scenario")c.scenario=scenario_named(value);
                        else if(arg=="--losses")c.losses_file=value;
                        else if(arg=="--threads") {
                            const auto n=parse_integer(value);
                            if(n<1 || n>256)throw std::invalid_argument("Threads must be in 1..256");
                            threads=static_cast<int>(n);
                        } else throw std::invalid_argument("Unknown option: "+arg);
                    }
                }
#ifndef MONTE_CARLO_HYBRID
                if(threads!=1)throw std::invalid_argument("MPI-only mode requires --threads 1; use hybrid for multiple threads");
#endif
                validate(c);
            } catch(const std::exception& e) {std::cerr<<"Error: "<<e.what()<<'\n';status=1;}
        }
        MPI_Bcast(&status,1,MPI_INT,0,MPI_COMM_WORLD);
        if(status) {
            if(rank==0 && status==2)std::cout<<"Usage: mpi/hybrid [--scenario phishing|ransomware|dos] [--trials N] [--seed S] [--batch-size B] [--threads T] [--csv] [--losses FILE] [--self-test]\n";
            MPI_Finalize();return status==2?0:1;
        }
        std::uint64_t numbers[3]={c.trials,c.seed,c.batch};
        double parameters[7]={c.scenario.rate.low,c.scenario.rate.mode,c.scenario.rate.high,
            c.scenario.loss.low,c.scenario.loss.mode,c.scenario.loss.high,c.scenario.threshold};
        int flags[2]={threads,c.self_test?1:0};
        MPI_Bcast(numbers,3,MPI_UINT64_T,0,MPI_COMM_WORLD);
        MPI_Bcast(parameters,7,MPI_DOUBLE,0,MPI_COMM_WORLD);
        MPI_Bcast(flags,2,MPI_INT,0,MPI_COMM_WORLD);
        c.trials=numbers[0];c.seed=numbers[1];c.batch=numbers[2];threads=flags[0];
        c.scenario.rate={parameters[0],parameters[1],parameters[2]};
        c.scenario.loss={parameters[3],parameters[4],parameters[5]};c.scenario.threshold=parameters[6];
        if(flags[1]) {
            distributed_self_test(threads,rank,ranks);
            MPI_Finalize();return 0;
        }
        auto result=simulate_distributed(c,threads,rank,ranks);
        if(rank==0) {
            const auto start=std::chrono::steady_clock::now();
            const auto st=summarize(result.values,c.scenario.threshold);
            const double stats_s=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
#ifdef MONTE_CARLO_HYBRID
            const char* mode="hybrid";
#else
            const char* mode="mpi";
#endif
            std::cout<<std::setprecision(17);
            if(c.csv) {
                std::cout<<"mode,ranks,threads_per_rank,total_workers,scenario,trials,seed,batch_size,mean_pkr,median_pkr,p95_pkr,probability_exceeding,mean_standard_error_pkr,simulation_seconds,statistics_seconds\n";
                std::cout<<mode<<','<<ranks<<','<<result.actual_threads<<','<<ranks*result.actual_threads<<','
                    <<c.scenario.name<<','<<c.trials<<','<<c.seed<<','<<c.batch<<','<<st.mean<<','<<st.median<<','<<st.p95<<','
                    <<st.exceedance<<','<<st.mean_se<<','<<result.seconds<<','<<stats_s<<'\n';
            } else {
                std::cout<<"Execution: "<<mode<<"\nActual ranks: "<<ranks<<"\nActual threads per rank: "<<result.actual_threads
                    <<"\nTotal workers: "<<ranks*result.actual_threads<<"\nScenario: "<<c.scenario.name<<"\nTrials: "<<c.trials
                    <<"\nMean annual loss (PKR): "<<st.mean<<"\nMedian (PKR): "<<st.median<<"\np95 (PKR): "<<st.p95
                    <<"\nExceedance probability: "<<st.exceedance<<"\nSimulation and collection seconds: "<<result.seconds
                    <<"\nStatistics seconds: "<<stats_s<<'\n';
            }
            if(!c.losses_file.empty()) {
                std::ofstream file(c.losses_file);
                if(!file)throw std::runtime_error("Cannot open loss output file");
                file<<"trial,annual_loss_pkr\n"<<std::setprecision(17);
                for(std::size_t i=0;i<result.values.size();++i)file<<i<<','<<result.values[i]<<'\n';
                file.close();if(!file)throw std::runtime_error("Writing loss output failed");
            }
        }
        MPI_Finalize();return 0;
    } catch(const std::exception& e) {
        std::cerr<<"Rank "<<rank<<" error: "<<e.what()<<'\n';
        MPI_Abort(MPI_COMM_WORLD,1);return 1;
    }
}
