# Demo sound effects

Both videos use [Blood’s audio library](https://github.com/anomalyco/blood/tree/v0.0.22/pkg/audio) at v0.0.22. The shared renderer uses its noise generator, state-variable filter and WAV encoder for the typing, clicks and transitions. It reads no audio files. Each video uses one sweep for the benchmark reveal, with shorter mechanical clicks and impacts elsewhere. The final stereo mix combines these effects with an original instrumental score generated separately with Sound. The renderer here produces the effects alone.

From this directory with Blood 0.0.22 and Clang 19 installed, run

```sh
blood pkg fetch
blood build --release -o foley
./foley
```

This produces platelet.wav and hemostat.wav at 48 kHz. The command replaces previous renders in this directory.
