#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>
#include <string>
#include <vector>

#include <sys/resource.h>

#include "collision/collision_engine.hpp"
#include "collision/world.hpp"

namespace {

using Clock = std::chrono::steady_clock;

struct Options {
    int n = 1000;
    std::string mode = "both"; ///< brute | hash | both
    int repeat = 3;
    std::uint64_t seed = 12345;
    double cellSize = 16.0;
    double worldSize = 0.0; ///< 0 => auto
    std::string csvPath;
    std::string exportPath;
    bool verify = false;
    bool quiet = false;
};

struct MemoryInfo {
    long peakKb = 0;
    long rssKb = 0;
};

struct TimingStats {
    double mean = 0.0;
    double min = 0.0;
    double max = 0.0;
};

struct RunResult {
    std::vector<double> times;
    std::size_t collisions = 0;
    std::size_t candidateTests = 0;
    double cpuUserSec = 0.0; ///< user CPU time over all repeats
    double cpuSysSec = 0.0;  ///< system CPU time over all repeats
    double wallSec = 0.0;    ///< wall time over all repeats
};

struct CpuTimes {
    double user = 0.0;
    double sys = 0.0;
};

CpuTimes readCpuTimes() {
    rusage usage{};
    getrusage(RUSAGE_SELF, &usage);
    auto seconds = [](const timeval& tv) {
        return static_cast<double>(tv.tv_sec) +
               static_cast<double>(tv.tv_usec) / 1e6;
    };
    return {seconds(usage.ru_utime), seconds(usage.ru_stime)};
}

const char* compilerName() {
#if defined(__clang__)
    return "clang " __VERSION__;
#elif defined(__GNUC__)
    return "gcc " __VERSION__;
#else
    return "unknown";
#endif
}

MemoryInfo readMemoryInfo() {
    MemoryInfo info;
    std::ifstream status("/proc/self/status");
    std::string line;
    while (std::getline(status, line)) {
        if (line.rfind("VmHWM:", 0) == 0) {
            info.peakKb = std::stol(line.substr(6));
        } else if (line.rfind("VmRSS:", 0) == 0) {
            info.rssKb = std::stol(line.substr(6));
        }
    }
    return info;
}

void printUsage(const char* exe) {
    std::printf(
        "2D collision engine benchmark\n\n"
        "Usage: %s [options]\n\n"
        "  --n <int>          object count (default 1000)\n"
        "  --mode <mode>      brute | hash | both (default both)\n"
        "  --repeat <int>     runs per mode (default 3)\n"
        "  --seed <uint>      RNG seed (default 12345)\n"
        "  --cell <double>    spatial-hash cell size (default 16)\n"
        "  --world <double>   world side length, 0 = auto (default 0)\n"
        "  --csv <path>       append a result row to this CSV file\n"
        "  --export <path>    write the generated scene as CDW1 binary\n"
        "  --verify           compare brute force and hash pair sets\n"
        "  --quiet            only CSV/verify output\n"
        "  -h, --help         show this help\n",
        exe);
}

bool parseOptions(int argc, char** argv, Options& opts) {
    for (int i = 1; i < argc; ++i) {
        const std::string arg = argv[i];
        auto value = [&](const char* name) -> std::string {
            if (i + 1 >= argc) {
                std::fprintf(stderr, "%s requires a value\n", name);
                std::exit(1);
            }
            return argv[++i];
        };

        if (arg == "--n") {
            opts.n = std::stoi(value("--n"));
        } else if (arg == "--mode") {
            opts.mode = value("--mode");
        } else if (arg == "--repeat") {
            opts.repeat = std::stoi(value("--repeat"));
        } else if (arg == "--seed") {
            opts.seed = std::stoull(value("--seed"));
        } else if (arg == "--cell") {
            opts.cellSize = std::stod(value("--cell"));
        } else if (arg == "--world") {
            opts.worldSize = std::stod(value("--world"));
        } else if (arg == "--csv") {
            opts.csvPath = value("--csv");
        } else if (arg == "--export") {
            opts.exportPath = value("--export");
        } else if (arg == "--verify") {
            opts.verify = true;
        } else if (arg == "--quiet") {
            opts.quiet = true;
        } else if (arg == "-h" || arg == "--help") {
            printUsage(argv[0]);
            return false;
        } else {
            std::fprintf(stderr, "unknown option: %s\n", arg.c_str());
            printUsage(argv[0]);
            return false;
        }
    }

    if (opts.n < 0 || opts.repeat < 1 || opts.cellSize <= 0.0) {
        std::fprintf(stderr, "invalid numeric option\n");
        return false;
    }
    if (opts.mode != "brute" && opts.mode != "hash" && opts.mode != "both") {
        std::fprintf(stderr, "invalid --mode: %s\n", opts.mode.c_str());
        return false;
    }
    return true;
}

collision::CollisionEngine makeEngine(
    std::vector<std::unique_ptr<collision::Shape>>& shapes, double cellSize) {
    collision::CollisionEngine engine(cellSize);
    engine.reserve(shapes.size());
    for (auto& shape : shapes) {
        engine.addShape(std::move(shape));
    }
    return engine;
}

TimingStats summarize(const std::vector<double>& times) {
    TimingStats stats;
    if (times.empty()) {
        return stats;
    }
    double sum = 0.0;
    stats.min = times.front();
    stats.max = times.front();
    for (const double t : times) {
        sum += t;
        stats.min = std::min(stats.min, t);
        stats.max = std::max(stats.max, t);
    }
    stats.mean = sum / static_cast<double>(times.size());
    return stats;
}

RunResult runMode(collision::CollisionEngine& engine, const std::string& mode,
                  int repeat) {
    RunResult result;
    result.times.reserve(static_cast<std::size_t>(repeat));
    const CpuTimes cpu0 = readCpuTimes();
    for (int r = 0; r < repeat; ++r) {
        const auto start = Clock::now();
        if (mode == "hash") {
            result.collisions = engine.forEachBroadPhase([](int, int) {});
        } else {
            result.collisions = engine.forEachBruteForce([](int, int) {});
        }
        const auto end = Clock::now();
        result.times.push_back(
            std::chrono::duration<double>(end - start).count());
    }
    const CpuTimes cpu1 = readCpuTimes();
    result.cpuUserSec = cpu1.user - cpu0.user;
    result.cpuSysSec = cpu1.sys - cpu0.sys;
    for (const double t : result.times) {
        result.wallSec += t;
    }

    if (mode == "hash") {
        result.candidateTests = engine.lastCandidateTests();
    } else {
        const std::size_t n = engine.size();
        result.candidateTests = n * (n - 1) / 2;
    }
    return result;
}

void appendCsv(const Options& opts, const std::string& mode,
               const TimingStats& stats, std::size_t collisions,
               std::size_t candidateTests, const MemoryInfo& memory,
               double worldSize, const RunResult& run) {
    bool needHeader = false;
    {
        std::ifstream in(opts.csvPath);
        needHeader = !in.good() || in.peek() == std::char_traits<char>::eof();
    }

    std::ofstream out(opts.csvPath, std::ios::app);
    if (!out) {
        std::fprintf(stderr, "cannot open CSV file: %s\n", opts.csvPath.c_str());
        return;
    }
    if (needHeader) {
        out << "n,mode,repeats,mean_sec,min_sec,max_sec,collisions,"
               "candidate_tests,peak_rss_kb,rss_kb,cell_size,world_size,seed,"
               "compiler,cpu_user_sec,cpu_sys_sec,cpu_pct\n";
    }
    out << std::fixed << std::setprecision(6) << opts.n << ',' << mode << ','
        << opts.repeat << ',' << stats.mean << ',' << stats.min << ','
        << stats.max << ',' << collisions << ',' << candidateTests << ','
        << memory.peakKb << ',' << memory.rssKb << ','
        << std::setprecision(3) << opts.cellSize << ',' << worldSize << ','
        << opts.seed << ',' << compilerName() << ',' << std::setprecision(6)
        << run.cpuUserSec << ',' << run.cpuSysSec << ',' << std::setprecision(1)
        << (run.wallSec > 0.0
                ? 100.0 * (run.cpuUserSec + run.cpuSysSec) / run.wallSec
                : 0.0)
        << '\n';
}

} // namespace

int main(int argc, char** argv) {
    Options opts;
    if (!parseOptions(argc, argv, opts)) {
        return 1;
    }

    auto config =
        collision::makeWorldConfig(opts.n, opts.cellSize, opts.seed);
    if (opts.worldSize > 0.0) {
        config.size = opts.worldSize;
    }

    auto shapes = collision::generateWorld(config);

    if (!opts.exportPath.empty()) {
        if (!collision::exportWorld(opts.exportPath, shapes)) {
            std::fprintf(stderr, "cannot export world: %s\n",
                         opts.exportPath.c_str());
            return 1;
        }
        if (!opts.quiet) {
            std::printf("exported %zu shapes to %s\n", shapes.size(),
                        opts.exportPath.c_str());
        }
    }

    auto engine = makeEngine(shapes, opts.cellSize);

    if (opts.verify) {
        auto brute = engine.detectBruteForce();
        auto hash = engine.detectBroadPhase();
        std::sort(brute.begin(), brute.end());
        std::sort(hash.begin(), hash.end());
        const bool ok = brute == hash;
        std::printf("[verify] n=%d brute_pairs=%zu hash_pairs=%zu %s\n", opts.n,
                    brute.size(), hash.size(), ok ? "OK" : "MISMATCH");
        if (!ok) {
            return 2;
        }
    }

    std::vector<std::string> modes;
    if (opts.mode == "both") {
        modes = {"brute", "hash"};
    } else {
        modes = {opts.mode};
    }

    for (const auto& mode : modes) {
        const RunResult result = runMode(engine, mode, opts.repeat);
        const TimingStats stats = summarize(result.times);
        const MemoryInfo memory = readMemoryInfo();

        if (!opts.quiet) {
            std::printf(
                "[%s] n=%d repeats=%d mean=%.6fs min=%.6fs max=%.6fs "
                "collisions=%zu candidates=%zu peak=%.1fMB rss=%.1fMB cpu=%.1f%%\n",
                mode.c_str(), opts.n, opts.repeat, stats.mean, stats.min,
                stats.max, result.collisions, result.candidateTests,
                static_cast<double>(memory.peakKb) / 1024.0,
                static_cast<double>(memory.rssKb) / 1024.0,
                result.wallSec > 0.0 ? 100.0 * (result.cpuUserSec + result.cpuSysSec) /
                                           result.wallSec
                                     : 0.0);
        }

        if (!opts.csvPath.empty()) {
            appendCsv(opts, mode, stats, result.collisions,
                      result.candidateTests, memory, config.size, result);
        }
    }

    return 0;
}
