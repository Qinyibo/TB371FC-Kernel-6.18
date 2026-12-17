extern "C" [[noreturn]] void abort(void);
namespace std { namespace __1 {
__attribute__((visibility("hidden")))
void __libcpp_verbose_abort(const char*, ...) { abort(); }
}}
