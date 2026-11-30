# A first rack

1. **Add a chain**: Main menu > Add Chain > Audio Input (or Instrument for a synth).
2. **Add an effect**: the processor options' Insert Audio Processor, or the chain's empty slot. The list shows one row
   per plugin; PH rows carry `(PH)`, and the side panel says what the plugin is, how it runs ("LV2, run by
   plugin-hostd") and its measured standing (stars and gears).

   ![The plugin list](img/menu-filter-eq.png)

3. **Play.** The bottom line of the list shows the chain's estimate: latency, CPU, memory, workers.

   ![The estimate line](img/menu-analyzer.png)

4. **Turn the knobs**: the four encoders move the page's four controls. A plugin that describes a panel (the omx
   effects) shows its panel screen; see [Panels on the touch screen](panels.md).
5. **Save**: a snapshot keeps the chain, the values and the processor's options; see
   [Presets and snapshots](presets-and-snapshots.md).
