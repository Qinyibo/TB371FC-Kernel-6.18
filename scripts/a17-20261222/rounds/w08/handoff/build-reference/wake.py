from stage import *
p=a/'wow.c'
old=(w/'base'/p).read_text()
assert hashlib.sha256(old.encode()).hexdigest()=='ea889979f957d9f142ab14842833160d98f9a83d82ad0e0ce977369a4a575c47'
s=replace(old,'#include <linux/delay.h>','#include <linux/delay.h>\n#include <linux/property.h>')
marker='static int ath11k_vif_wow_set_wakeups('
s=replace(s,marker,'''/* On wake-capable boards use the associated station's current address.
 * Native 802.11 receives downlink frames at addr1, Ethernet at h_dest.
 */
static int ath11k_wow_add_sta_pattern(struct ath11k_vif *arvif)
{
\tstruct ath11k *ar = arvif->ar;
\tu8 mask[ETH_ALEN];
\tu32 offset = 0;

\tif (ar->wmi->wmi_ab->wlan_resource_config.rx_decap_mode ==
\t    ATH11K_HW_TXRX_NATIVE_WIFI)
\t\toffset = offsetof(struct ieee80211_hdr_3addr, addr1);

\teth_broadcast_addr(mask);
\treturn ath11k_wmi_wow_add_pattern(ar, arvif->vdev_id, 0,
\t\t\t\t\t  arvif->vif->addr, mask, ETH_ALEN, offset);
}

'''+marker)
s=replace(s,'\t\tif (wowlan->magic_pkt)', '''\t\tif (wowlan->gtk_rekey_failure)
\t\t\t__set_bit(WOW_GTK_ERR_EVENT, &wow_mask);

\t\t/* Userspace selects connected standby. Respect explicit filters. */
\t\tif (wowlan->disconnect && arvif->is_up && !wowlan->n_patterns &&
\t\t    !wowlan->nd_config && !arvif->vif->p2p &&
\t\t    device_property_read_bool(ar->ab->dev, "wakeup-source")) {
\t\t\tret = ath11k_wow_add_sta_pattern(arvif);
\t\t\tif (ret)
\t\t\t\treturn ret;
\t\t\t__set_bit(WOW_PATTERN_MATCH_EVENT, &wow_mask);
\t\t}

\t\tif (wowlan->magic_pkt)''')
s=replace(s,'\tlist_for_each_entry(arvif, &ar->arvifs, list) {\n\t\tret = ath11k_mac_vif_set_keepalive', '''\t/* RX wake needs no periodic NULL frames. */
\tif (device_property_read_bool(ar->ab->dev, "wakeup-source"))
\t\treturn 0;

\tlist_for_each_entry(arvif, &ar->arvifs, list) {
\t\tret = ath11k_mac_vif_set_keepalive''')
dep(p,old,s,'0001-ath11k-wake.patch')
p=Path('Documentation/devicetree/bindings/net/wireless/qcom,ath11k-pci.yaml')
old=(w/'base'/p).read_text()
new=replace(old,'  qcom,calibration-variant:', '  wakeup-source: true\n\n  qcom,calibration-variant:')
dep(p,old,new,'0002-wakeup-source-binding.patch')
(w/'wifi-wakeup.dtsi').write_bytes(b'&{/soc@0/pcie@1c00000/pcie@0/wifi@0} {\n\twakeup-source;\n};\n')
(w/'wpa_supplicant_overlay.conf').write_bytes(b'wowlan_triggers=disconnect gtk_rekey_failure\nwowlan_disconnect_on_deinit=1\n')
