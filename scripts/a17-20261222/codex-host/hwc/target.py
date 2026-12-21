from pathlib import Path
import difflib,hashlib
root=Path(__file__).parent
patch=[]
def change(rel,edits):
    old=(root/'base'/rel).read_text()
    new=old
    for before,after in edits:
        assert new.count(before)==1,(rel,before)
        new=new.replace(before,after)
    p=root/'candidate'/rel
    p.parent.mkdir(exist_ok=True,parents=True)
    p.write_text(new,newline='\n')
    patch.extend(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'a/'+rel,'b/'+rel))
change('hwc/HwcLayer.h',[
('  CompositionType GetSfType() const {','''  TransferFunction GetTransferFunction() const {
    return transfer_func_;
  }
  CompositionType GetSfType() const {''')])
change('hwc/HwcDisplay.h',[
('#include <ui/ColorSpace.h>','#include <ui/ColorSpace.h>\n#include <ui/GraphicTypes.h>'),
('    std::vector<ILayerId> punch_out_layers;','''    std::vector<ILayerId> punch_out_layers;
    std::optional<ui::PixelFormat> client_target_format;''')])
change('hwc/HwcDisplay.cpp',[
('''  std::vector<ChangedLayer> changed_layers;
  for (auto &[id, layer] : layers_) {''','''  std::vector<ChangedLayer> changed_layers;
  bool hdr_client = false;
  bool device_layer = false;
  for (auto &[id, layer] : layers_) {'''),
('''    if (layer.IsTypeChanged()) {''','''    if (layer.GetValidatedType() == CompositionType::kClient) {
      const auto transfer = layer.GetTransferFunction();
      hdr_client |= transfer == TransferFunction::kPq ||
                    transfer == TransferFunction::kHlg;
    } else if (layer.GetValidatedType() != CompositionType::kDeviceOccluded) {
      device_layer = true;
    }
    if (layer.IsTypeChanged()) {'''),
('''  return ValidateResult{
      .changed_layers = std::move(changed_layers),
      .punch_out_layers = std::move(punch_out_layers),
''','''  // Preserve tone-mapped highlights up to scanout. Two alpha bits are
  // insufficient for a client target blended with device layers.
  std::optional<ui::PixelFormat> target;
  if (!is_virtual_ && !has_hdr_support_ &&
      (color_mode_ == ColorMode::kNative || color_mode_ == ColorMode::kSrgb) &&
      GetPipe().primary_plane && GetPipe().connector->Get()->IsInternal() &&
      GetPipe().primary_plane->Get()->IsFormatSupported(DRM_FORMAT_ABGR2101010)) {
    const auto &previous = client_layer_.GetLayerData().bi;
    if (hdr_client && !device_layer) {
      target = ui::PixelFormat::RGBA_1010102;
    } else if (previous && previous->format == DRM_FORMAT_ABGR2101010 &&
               NeedsClientLayerUpdate()) {
      target = ui::PixelFormat::RGBA_8888;
    }
  }

  return ValidateResult{
      .changed_layers = std::move(changed_layers),
      .punch_out_layers = std::move(punch_out_layers),
      .client_target_format = target,
''')])
change('hwc3/CommandResultWriter.h',[
('#include <aidl/android/hardware/graphics/composer3/CommandError.h>','#include <aidl/android/hardware/graphics/composer3/ClientTargetPropertyWithBrightness.h>\n#include <aidl/android/hardware/graphics/composer3/CommandError.h>'),
('  std::optional<DisplayRequest> display_request_changes;','  std::optional<DisplayRequest> display_request_changes;\n  std::optional<ClientTargetPropertyWithBrightness> client_target;'),
('           display_request_changes.has_value();','           display_request_changes.has_value() || client_target.has_value();'),
('    display_request_changes.reset();','    display_request_changes.reset();\n    client_target.reset();'),
('''      results_->emplace_back(*changes.display_request_changes);
    }''','''      results_->emplace_back(*changes.display_request_changes);
    }
    if (changes.client_target) {
      results_->emplace_back(*changes.client_target);
    }''')])
change('hwc3/ComposerClientUtils.cpp',[
('''    auto [changed_layers,
          punch_out_layers] = display->ValidateStagedComposition();''','''    auto [changed_layers, punch_out_layers,
          target] = display->ValidateStagedComposition();
    if (target) {
      auto& request = changes.client_target.emplace();
      request.display = command.display;
      request.clientTargetProperty.pixelFormat =
          static_cast<common::PixelFormat>(*target);
      request.clientTargetProperty.dataspace = common::Dataspace::SRGB;
      request.brightness = 1.0F;
      request.dimmingStage = DimmingStage::LINEAR;
    }''')])
p=root.parent/'target.patch'
p.write_text(''.join(patch),encoding='utf8',newline='\n')
print(hashlib.sha256(p.read_bytes()).hexdigest())
