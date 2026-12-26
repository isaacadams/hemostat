# Earlier demo sound effects

The current film uses the [Bloodshot score and effects](../bloodshot/). The Blood 0.0.22 files here are an archive of the previous effects generator.

From this directory with Blood 0.0.22 and Clang 19 installed, run

```sh
blood pkg fetch
blood build --release -o foley
./foley
```

This produces platelet.wav and hemostat.wav at 48 kHz. The command replaces previous renders in this directory.
