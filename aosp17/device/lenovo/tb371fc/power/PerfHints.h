#pragma once
#include <memory>
#include <string>

namespace tb371fc {
struct PerfHints {
    virtual ~PerfHints() = default;
    virtual bool start(const std::string& name, int durationMs) = 0;
    virtual bool end(const std::string& name) = 0;
};
std::unique_ptr<PerfHints> loadHints();
}
