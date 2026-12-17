// SPDX-License-Identifier: Apache-2.0
//! Single KTZ8866 panel backlight for TB371FC.

use android_hardware_light::aidl::android::hardware::light::{
    HwLight::HwLight, HwLightEffect::HwLightEffect, HwLightState::HwLightState,
    ILights::{BnLights, ILights}, LightType::LightType,
};
use binder::{BinderFeatures, ExceptionCode, Interface, Status};
use std::fs::OpenOptions;
use std::io::Write;

const PANEL: i32 = 1;
const BRIGHTNESS: &str = "/sys/class/backlight/panel0-backlight/brightness";

struct Panel;
impl Interface for Panel {}

impl ILights for Panel {
    fn getLights(&self) -> binder::Result<Vec<HwLight>> {
        Ok(vec![HwLight {
            id: PANEL,
            ordinal: 0,
            r#type: LightType::BACKLIGHT,
            minUpdatePeriodMillis: 0,
        }])
    }

    fn setLightState(&self, id: i32, state: &HwLightState) -> binder::Result<()> {
        if id != PANEL {
            return Err(Status::new_exception(ExceptionCode::UNSUPPORTED_OPERATION, None));
        }
        // Android luminance, ignoring alpha even for opaque black.
        let [_, r, g, b] = state.color.to_be_bytes();
        let level = (77 * r as u32 + 150 * g as u32 + 29 * b as u32) >> 8;
        OpenOptions::new()
            .write(true)
            .open(BRIGHTNESS)
            .and_then(|mut file| file.write_all(level.to_string().as_bytes()))
            .map_err(|e| Status::new_service_specific_error_str(1, Some(e.to_string())))
    }

    fn setLightEffects(&self, _effects: &[HwLightEffect]) -> binder::Result<()> {
        Err(Status::new_exception(ExceptionCode::UNSUPPORTED_OPERATION, None))
    }
}

fn main() {
    binder::ProcessState::set_thread_pool_max_thread_count(0);
    let panel = BnLights::new_binder(Panel, BinderFeatures::default());
    binder::add_service(&format!("{}/default", Panel::get_descriptor()), panel.as_binder())
        .expect("Cannot register ILights/default");
    binder::ProcessState::join_thread_pool()
}
