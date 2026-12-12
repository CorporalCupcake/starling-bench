# Replaying the external engines

[Saline v1](../protocols/saline-v1.json) uses one [C++ entry point](saline.cpp)
compiled separately for [Kitware Pulse](https://gitlab.kitware.com/physiology/engine/-/tree/REL_4_4_0)
and [BioGears](https://github.com/BioGearsEngine/core/tree/8.2.0).
Each profile starts in a new process. Neither upstream source tree
was modified. Starling's implementation is private. Its
[submitted observations](../submissions/starling.json) can be scored
in exactly the same way.

## Build environment

We ran on arm64 macOS 27.2.1 with Apple Clang 21.0.0, CMake 4.4.4,
Unix Makefiles, JDK 17 and Python 3.11 or newer. Upstream builds fetch
additional dependencies. Refer to the upstream projects for platform
support, build prerequisites and licensing. No engine libraries are
distributed here. These commands describe this environment. A different
host, build directory or dependency set can change binary digests.

Start in this directory with a new scratch directory and zsh. The
[collector](external.py) checks the release and tracked source changes.

```zsh
set -eu
adapter=$PWD
src=$adapter/saline.cpp
work=$(mktemp -d)
cd "$work"
git clone --depth 1 --branch REL_4_4_0 https://gitlab.kitware.com/physiology/engine.git pulse
git clone --depth 1 --branch 8.2.0 https://github.com/BioGearsEngine/core.git biogears
test "$(git -C pulse rev-parse HEAD)" = 5e29e5b13710a08cec90874be7d36ecb192ebcda
test "$(git -C biogears rev-parse HEAD)" = c5227b63888a7b600087f6aeff7c5649d9b7e8f9
```

## Pulse

The first stage builds the common dependencies. The second enables
the Java data reader. In a fresh installation run the upstream reader
once to generate substances and healthy settings from the shipped data.

```zsh
export CMAKE_BUILD_PARALLEL_LEVEL=2
cmake -S pulse -B pulse-build -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX=$PWD/pulse-build/install -DPulse_JAVA_API=OFF \
  -DPulse_PYTHON_API=OFF -DPulse_GEN_DATA=OFF -DPulse_DOWNLOAD_BASELINES=OFF
cmake --build pulse-build --target Eigen3 absl protobuf --parallel 2
export JAVA_HOME="$(/usr/libexec/java_home -v 17)"
cmake -S pulse -B pulse-build -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX=$PWD/pulse-build/install -DPulse_JAVA_API=ON \
  -DPulse_PYTHON_API=OFF -DPulse_GEN_DATA=OFF -DPulse_DOWNLOAD_BASELINES=OFF
cmake --build pulse-build --target Pulse --parallel 2
(
  root=$PWD
  cd pulse-build/install/bin
  for d in substances patients environments nutrition ecg config; do test ! -e "$d"; done
  "$JAVA_HOME/bin/java" -Djava.library.path=. -classpath "Pulse.jar:$root/pulse/src/java/jar/*" \
    com.kitware.pulse.dataset.DataSetReader
  test -s substances/compounds/Saline.json
)
```

## BioGears

Use [CodeSynthesis XSD 4.2 for macOS arm64](https://codesynthesis.com/download/xsd/4.2/macos/macos13.5/aarch64/),
including its matching headers and Xerces package. Pulse's superbuild
already provides Eigen. We prepared the generated schema subdirectories
before invoking the build target. Our original search path also contained
a locally built Xerces 3.3.0. The compilation dependencies and linked
library identified the packaged 3.2 series. The unused search path is
omitted here.

```zsh
mkdir xsd-mac
(
  cd xsd-mac
  base=https://codesynthesis.com/download/xsd/4.2/macos/macos13.5/aarch64/
  cat > packages.sha256 <<'SHA'
95ba7ef11a9df8adb0d37f60bfac7298dcb38620b1ad2502363c681ad99f62c0 *libxerces-c-3.2.4+2-aarch64-macos13.5-clang14.tar.xz
d4c9bf54edfea95588d64504c68d048ba23989545baa1c0b27e34151676e9e63 *libxsd-4.2.0-macos.tar.xz
3e5e4767c44401105ccba01399451387be60bf122ffd6ed28f9c13d0fce9677e *xsd-4.2.0-aarch64-macos13.5.tar.xz
SHA
  while read -r digest item; do
    name=${item#\*}
    curl -fLSs "$base$name" -o "$name"
  done < packages.sha256
  shasum -a 256 --check packages.sha256
  for file in *.tar.xz; do tar --strip-components=3 -xf "$file"; done
)
cmake -S biogears -B bio-build -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="$PWD/bio-build/install" -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DBiogears_BUILD_DOCUMENTATION=OFF \
  -DCMAKE_PREFIX_PATH="$PWD/pulse-build/External/Eigen3/install;$PWD/xsd-mac" \
  -DCodeSynthesis_EXECUTABLE="$PWD/xsd-mac/bin/xsd" \
  -DCodeSynthesis_INCLUDE_DIR="$PWD/xsd-mac/include"
top=$PWD/bio-build/projects/biogears/generated/biogears/schema
(cd biogears/share/xsd && find . -type d -exec mkdir -p "$top/{}" \;)
cmake --build bio-build --target libbiogears --parallel 2
```

## Compile and collect

Use the two builds' own include paths. For the Pulse static library,
the following reads the library list produced for the upstream driver.

```zsh
b=$PWD/bio-build/projects/biogears/libBiogears/CMakeFiles/libbiogears.dir
p=$PWD/pulse-build/Innerbuild/src/cpp/CMakeFiles/Pulse.dir
cflags=$(sed -n 's/^CXX_INCLUDES = //p' "$p/flags.make")
clang++ -std=c++20 -O2 -DUSE_BIOGEARS @"$b/includes_CXX.rsp" \
  -c "$src" -o saline-bio.o
clang++ -std=c++20 -O2 ${=cflags} -c "$src" -o saline-pulse.o
lib=$PWD/bio-build/outputs/Release/lib
clang++ -std=c++20 -O2 saline-bio.o -L"$lib" -Wl,-rpath,"$lib" \
  -Wl,-rpath,"$PWD/xsd-mac/lib" -lbiogears -lbiogears_cdm \
  -lbiogears_io -lbiogears_common_st -o saline-bio
python3 - <<'PY'
from pathlib import Path
import shlex
import subprocess

folder = Path('pulse-build/Innerbuild/src/cpp/scenario_driver')
args = shlex.split((folder / 'CMakeFiles/PulseScenarioDriver.dir/link.txt').read_text())
libs = args[args.index('PulseScenarioDriver')+1:]
for lib in libs:
    if not lib.endswith('.a') and lib not in ('-lz', '-Wl,-framework,CoreFoundation'):
        raise ValueError(lib)
out = Path.cwd()
subprocess.run(['clang++', str(out / 'saline-pulse.o'), '-o', str(out / 'saline-pulse'),
                *libs], check=True, cwd=folder)
PY
```

Run each executable through the collector in a fresh runtime. The output
directory for model logs must be new. Inspect those logs locally. The
collector reads only the clock and sample records for measurement.
Warnings and event messages are carried as context and should be
reviewed before public submission.

```zsh
python3 "$adapter/external.py" Pulse saline-pulse pulse pulse-build/install/bin \
  pulse-logs > pulse.json
python3 "$adapter/external.py" BioGears saline-bio biogears bio-build/runtime \
  bio-logs > biogears.json
python3 "$adapter/../score.py" pulse.json biogears.json "$adapter/../submissions/starling.json"
```

The two native engines used 0.02 s steps. We checked the pre-infusion
sample at 1,200 s and the final sample at 12,000 s. The collector allows
floating point summation error below half a step and rejects a missing or
extra step. The initial collection lost diagnostics when serializing the
profiles. We recovered those from the original logs without repeating or
selecting trials. All 72 external before/after values and all 24 external
endpoint scores were unchanged.

## Run costs

These single runs shared a busy workstation and had different wait times
and build prerequisites. The numbers record cost and cannot establish a
speed ranking. Compilation is excluded.

| Three profiles per engine | Elapsed seconds | User CPU seconds | System CPU seconds |
| --- | ---: | ---: | ---: |
| Starling | 3,809.22 | 19.63 | 4.04 |
| BioGears | 3,064.99 | 2,650.25 | 23.03 |
| Pulse | 1,556.00 | 1,322.18 | 10.95 |

Starling spent most of the elapsed time waiting for shared compute slots
while other validation runs were active. Each external result includes
initialisation and the three full runs at the product's normal step.
