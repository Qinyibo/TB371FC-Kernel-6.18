# Reproduce the weak placeholder in init/version.o. The real UTS_VERSION
# remains pinned for init/version-timestamp.o and the exported build banner.
init/utsversion-tmp.h: private override KBUILD_BUILD_VERSION :=
init/utsversion-tmp.h: private override KBUILD_BUILD_TIMESTAMP :=
