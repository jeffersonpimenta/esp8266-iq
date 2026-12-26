// Keeps functions of the vendor's PHY library that the SDK itself never or rarely calls, so that the host can call them by address
// (command "x"). The names come from the symbol table of libphy; the signatures are unknown and not needed here.
#include <Arduino.h>
extern "C" {
#define F(n) void n(void);
#define LIST F(tx_cont_en) F(tx_cont_dis) F(tsen_meas) F(phy_get_bb_evm) F(phy_get_bb_freqoffset) F(meas_tone_pwr_db) F(set_rf_freq_offset) \
  F(get_sar_dout) F(read_sar_dout) F(ram_get_fm_sar_dout) F(read_hw_noisefloor) F(get_chip_version) F(test_tout) F(set_dpd_bypass) \
  F(dpd_mem_write) F(dpd_scale_set) F(phy_get_vdd33) F(readvdd33) F(phy_debug_print) F(phy_dig_spur_set) F(phy_get_rxnf_param) \
  F(chip_v6_rxmax_ext_ana) F(chip_v6_get_sense) F(set_rx_gain_testchip_50) F(chan14_mic_cfg) F(phy_set_rx11b_reg) F(dig_11b_filt_sel)
LIST
#undef F
#define F(n) (const void *)n,
extern const void *const factory_table[] __attribute__((used)) = {LIST};
}
