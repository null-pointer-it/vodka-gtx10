#pragma once
#include <atomic>
#include <cstdint>
#include <cstddef>

// Each calling thread owns its slots. The registry writer increments the
// generation under the exclusive lock after updating the map. A miss reads
// both value and generation under the shared lock, including negative hits.
template<class Key, class Value, std::size_t N>
class GrappaCache {
    static_assert(N && !(N & (N - 1)));
    struct Entry { Key key; Value value; std::uint64_t version; };
    Entry entries[N]{};
public:
    template<class Load>
    Value get(Key key, const std::atomic<std::uint64_t>& generation, Load load) {
        auto bits = reinterpret_cast<std::uintptr_t>(key);
        auto& e = entries[((bits >> 4) ^ (bits >> 12) ^ (bits >> 20)) & (N - 1)];
        if (e.key != key || e.version != generation.load(std::memory_order_acquire)) {
            std::uint64_t version = 0;
            auto value = load(version);
            e = {key, value, version};
        }
        return e.value;
    }
};
