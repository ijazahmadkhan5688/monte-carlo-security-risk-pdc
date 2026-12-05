#pragma once
int main(int argc,char** argv) {
    try {
        Config c;
#ifdef MONTE_CARLO_OPENMP
        int requested_threads=1, actual_threads=0;
#endif
        for (int i=1;i<argc;++i) {
            const std::string arg=argv[i];
            if (arg=="--csv") c.csv=true;
            else if(arg=="--self-test") c.self_test=true;
            else if(arg=="--help") {
                std::cout << "Usage: simulator [--scenario phishing|ransomware|dos] [--trials N] "
                    "[--seed S] [--batch-size B] [--csv] [--losses FILE] [--self-test]\n";
#ifdef MONTE_CARLO_OPENMP
                std::cout << "OpenMP option: --threads P (1 to 256); default 1\n";
#endif
                return 0;
            } else {
                if (i+1>=argc) throw std::invalid_argument("Missing value for "+arg);
                const std::string value=argv[++i];
                if(arg=="--trials") c.trials=parse_integer(value);
                else if(arg=="--seed") c.seed=parse_integer(value);
                else if(arg=="--batch-size") c.batch=parse_integer(value);
                else if(arg=="--scenario") c.scenario=scenario_named(value);
                else if(arg=="--losses") c.losses_file=value;
#ifdef MONTE_CARLO_OPENMP
                else if(arg=="--threads") {
                    const auto count=parse_integer(value);
                    if(count<1 || count>256) throw std::invalid_argument("Threads must be between 1 and 256");
                    requested_threads=static_cast<int>(count);
                }
#endif
                else throw std::invalid_argument("Unknown option: "+arg);
            }
        }
        if(c.self_test) {
            self_test();
#ifdef MONTE_CARLO_OPENMP
            openmp_self_test(requested_threads);
#endif
            return 0;
        }
        validate(c);
        using Clock=std::chrono::steady_clock;
        const auto start=Clock::now();
#ifdef MONTE_CARLO_OPENMP
        const auto values=simulate_openmp(c,requested_threads,actual_threads);
#else
        const auto values=simulate(c);
#endif
        const auto simulated=Clock::now();
        const auto st=summarize(values,c.scenario.threshold);
        const auto summarized=Clock::now();
        const double simulation_s=std::chrono::duration<double>(simulated-start).count();
        const double stats_s=std::chrono::duration<double>(summarized-simulated).count();
        std::cout << std::setprecision(17);
        if(c.csv) {
#ifdef MONTE_CARLO_OPENMP
            std::cout << "requested_threads,actual_threads,";
#endif
            std::cout << "scenario,trials,seed,batch_size,rate_low,rate_mode,rate_high,loss_low_pkr,loss_mode_pkr,loss_high_pkr,threshold_pkr,mean_pkr,median_pkr,p95_pkr,probability_exceeding,mean_standard_error_pkr,simulation_seconds,statistics_seconds\n";
#ifdef MONTE_CARLO_OPENMP
            std::cout << requested_threads << ',' << actual_threads << ',';
#endif
            const auto r=c.scenario.rate,l=c.scenario.loss;
            std::cout << c.scenario.name<<','<<c.trials<<','<<c.seed<<','<<c.batch<<','
                <<r.low<<','<<r.mode<<','<<r.high<<','<<l.low<<','<<l.mode<<','<<l.high<<','
                <<c.scenario.threshold<<','<<st.mean<<','<<st.median<<','<<st.p95<<','
                <<st.exceedance<<','<<st.mean_se<<','<<simulation_s<<','<<stats_s<<'\n';
        } else {
#ifdef MONTE_CARLO_OPENMP
            std::cout << "Execution: OpenMP\nRequested threads: " << requested_threads
                      << "\nActual threads: " << actual_threads << '\n';
#endif
            std::cout << "Scenario: "<<c.scenario.name<<" (synthetic assumptions)\nTrials: "<<c.trials
                <<"\nSeed: "<<c.seed<<"\nBatch size: "<<c.batch
                <<"\nMean annual loss (PKR): "<<st.mean<<"\nMedian (PKR): "<<st.median
                <<"\n95th percentile (PKR): "<<st.p95<<"\nP(loss > "<<c.scenario.threshold
                <<" PKR): "<<st.exceedance<<"\nSimulation wall-clock seconds: "<<simulation_s
                <<"\nStatistics wall-clock seconds: "<<stats_s<<'\n';
        }
        if(!c.losses_file.empty()) {
            std::ofstream file(c.losses_file);
            if(!file) throw std::runtime_error("Cannot open loss output file");
            file<<"trial,annual_loss_pkr\n"<<std::setprecision(17);
            for(std::size_t i=0;i<values.size();++i) file<<i<<','<<values[i]<<'\n';
            file.close();
            if(!file) throw std::runtime_error("Writing loss output failed");
        }
        return 0;
    } catch(const std::exception& e) { std::cerr<<"Error: "<<e.what()<<'\n'; return 1; }
}
