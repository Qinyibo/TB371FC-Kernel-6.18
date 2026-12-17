#include "PerfHints.h"
#include <perfmgr/HintManager.h>
#include <chrono>

namespace tb371fc {
using android::perfmgr::HintManager;
class PixelHints final : public PerfHints {
    // The library owns its process singleton. The service loads it once.
    HintManager& manager;
  public:
    explicit PixelHints(HintManager& hints) : manager(hints) {}
    bool start(const std::string& name, int durationMs) override {
        if (durationMs == 0) return manager.DoHint(name);
        return manager.DoHint(name, std::chrono::milliseconds(durationMs));
    }
    bool end(const std::string& name) override { return manager.EndHint(name); }
};

std::unique_ptr<PerfHints> loadHints() {
    auto* manager = HintManager::GetFromJSON("/vendor/etc/powerhint.json", true);
    if (!manager) return nullptr;
    for (const auto* name : {"INTERACTION", "DISPLAY_UPDATE_IMMINENT", "LAUNCH", "ADPF_CPU"}) {
        if (!manager->IsHintSupported(name)) return nullptr;
    }
    return std::make_unique<PixelHints>(*manager);
}
}
