// Hidden functions of the ESP32-S3 PHY library, kept by the linker so that the host can call them by address (command "x").
extern "C" {
#define LIST F(phy_get_adc_rand) F(phy_chan_dump_cfg) F(start_tx_tone) F(start_tx_tone_step) F(stop_tx_tone) F(set_rf_freq_offset) \
  F(phy_force_rx_gain) F(phy_force_rx_gain_trig) F(meas_tone_pwr_db) F(read_hw_noisefloor) F(phy_get_noise_floor) F(phy_txtone_start) F(phy_txtone_stop)
#define F(n) void n(void);
LIST
#undef F
#define F(n) (const void *)n,
extern const void *const factory_table[] __attribute__((used)) = {LIST};
}
