"""Extract the selection and AIDL return blocks from the compiled candidate source."""
from pathlib import Path
import subprocess as sp,tempfile
r=Path(__file__).parent/'candidate'
src=(r/'hwc/HwcDisplay.cpp').read_text()
aidl=(r/'hwc3/ComposerClientUtils.cpp').read_text()
def take(body,first,after):
    a=body.index(first);return body[a:body.index(after,a)]
code=r'''
#include <cassert>
#include <cstdio>
#include <optional>
#include <vector>
#include <cstdint>
#define DRM_FORMAT_ABGR2101010 0x30334241u
#define DRM_FORMAT_ABGR8888 0x34324241u
enum class TransferFunction {kUnknown,kSrgb,kPq,kHlg};
enum class ColorMode{kNative,kSrgb,kP3};
enum class CompositionType{kClient,kDevice,kDeviceOccluded};
namespace ui{enum class PixelFormat{RGBA_8888=1,RGBA_1010102=43};}
namespace common{using PixelFormat=ui::PixelFormat;enum class Dataspace{SRGB};}
enum class DimmingStage{LINEAR};
struct Info {uint32_t format;};
struct Data {std::optional<Info> bi;};
struct Layer{
 CompositionType type; TransferFunction tf; Data data;
 auto GetValidatedType()const{return type;}
 auto GetTransferFunction()const{return tf;}
 auto &GetLayerData()const{return data;}
};
struct Plane{
 bool supports;bool internal;
 Plane* Get(){return this;}
 bool IsFormatSupported(unsigned f){assert(f==DRM_FORMAT_ABGR2101010);return supports;}
 bool IsInternal(){return internal;}
};
struct Pipe{Plane *primary_plane,*connector;};
struct Request{
 int display;struct{ui::PixelFormat pixelFormat;common::Dataspace dataspace;} clientTargetProperty;
 float brightness;DimmingStage dimmingStage;
};
struct {int display=37;} command;
struct Display{
 bool is_virtual_,has_hdr_support_;ColorMode color_mode_;
 Pipe pipe;Layer client_layer_;std::vector<Layer> layers;
 Pipe &GetPipe(){return pipe;}
 bool NeedsClientLayerUpdate()const{
    for(auto l:layers)if(l.type==CompositionType::kClient)return true;
    return false;
 }
 int validate(){
   struct {std::optional<Request> client_target;} changes;
   bool hdr_client=false,device_layer=false;
   for(auto &layer:layers){
'''
code+=take(src,'    if (layer.GetValidatedType() == CompositionType::kClient) {\n      const auto transfer','    if (layer.IsTypeChanged())')
code+='   }\n'
code+=take(src,'  // Preserve tone-mapped highlights','  return ValidateResult{')
code+=take(aidl,'    if (target) {\n      auto& request = changes.client_target.emplace();','    for (auto [layer_id, composition_type] : changed_layers)')
code+=r'''
   if(!changes.client_target)return 0;
   auto &x=*changes.client_target;
   assert(x.display==37 && x.brightness==1.0F && x.dimmingStage==DimmingStage::LINEAR);
   assert(x.clientTargetProperty.dataspace==common::Dataspace::SRGB);
   return static_cast<int>(x.clientTargetProperty.pixelFormat);
 }
};
int main(){
 const Layer pq{CompositionType::kClient,TransferFunction::kPq,{}},hlg{CompositionType::kClient,TransferFunction::kHlg,{}},sdr{CompositionType::kClient,TransferFunction::kSrgb,{}};
 const Layer device{CompositionType::kDevice,TransferFunction::kPq,{}},hidden{CompositionType::kDeviceOccluded,TransferFunction::kUnknown,{}};
 Plane plane{false,true};
 Display d{false,false,ColorMode::kNative,{&plane,&plane},sdr,{pq}};
 assert(d.validate()==0);
 plane.supports=true;
 assert(d.validate()==43);
 d.client_layer_.data.bi=Info{DRM_FORMAT_ABGR2101010};
 d.layers={sdr,hlg,hidden};assert(d.validate()==43);
 d.layers={hlg,device};assert(d.validate()==1);
 d.layers={device};assert(d.validate()==0);
 d.layers={sdr};assert(d.validate()==1);
 d.client_layer_.data.bi=Info{DRM_FORMAT_ABGR8888};
 assert(d.validate()==0);
 d.layers={hlg};d.is_virtual_=true;assert(d.validate()==0);
 d.is_virtual_=false;d.has_hdr_support_=true;assert(d.validate()==0);
 d.has_hdr_support_=false;plane.internal=false;assert(d.validate()==0);
 plane.internal=true;d.color_mode_=ColorMode::kP3;assert(d.validate()==0);
 d.color_mode_=ColorMode::kSrgb;assert(d.validate()==43);
 d.pipe.primary_plane=nullptr;assert(d.validate()==0);
 puts("PASS 13 transitions: AB30, native/sRGB, PQ, HLG, SDR, occlusion, mixed, bypass HDR output, virtual, external, WCG, unsupported, no physical plane");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/'target.cpp'; f.write_text(code)
    for c in ['g++','clang++']:
        run=Path(tmp)/'test'
        sp.run([c,'-std=c++17','-O2','-Wall','-Werror',str(f),'-o',str(run)],check=True)
        sp.run([str(run)],check=True)
