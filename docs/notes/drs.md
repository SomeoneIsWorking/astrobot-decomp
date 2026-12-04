# Dynamic resolution

The DRS controller keeps a step at `[this+0x28]` and a base at `[this+8]`, and applies
`[this+0xC] = clamp(base + step, 0, 4)`: five levels, a higher level a larger render.

- Under budget for 31 frames in a row (counter `[this+0x24]`), the step goes up, up to
  `[this+0x30]`.
- Over budget, the step goes down, but not below what `drs_min_step` (0x73e5ae0) returns.
- `drs_apply_level` (0x73e5ab1) is the `add r14d,[rbx+8]; mov [rbx+0xC],r14d` that stores the
  applied level.

The Windows AstroHybrid launcher's `fixed_1080p` option replaces that `add` with
`xor r14d,r14d; nop`, pinning the applied level at 0. On Linux at 1920x1080 output it made no
measurable difference to the frame rate in Aerial Garden (astrobot-linux issue 0005). Which render
size level 0 gives is not yet read.
