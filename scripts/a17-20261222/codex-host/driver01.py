from pathlib import Path
import hashlib,difflib,sys
w=Path(__file__).parent
base=Path('<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6/work')/'turnip/base'
patch=[]
def change(rel,edits):
    rel='src/freedreno/'+rel
    old=(base/rel).read_text()
    new=old
    for before,after,cnt in edits:
        assert new.count(before)==cnt,(rel,before,new.count(before))
        new=new.replace(before,after)
    patch.extend(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'a/'+rel,'b/'+rel))
    out=w/'mesa'/rel
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(new,encoding='utf8',newline='\n')
change('fdl/fd6_format_table.c',[
    ('   _T_(G8_B8_R8_420_UNORM,', '   _T_(X6G10_X6B10X6R10_420_UNORM, P010, WZYX),\n   _T_(G8_B8_R8_420_UNORM,',1)])
change('fdl/fd6_view.cc',[
    ('   case PIPE_FORMAT_G8_B8R8_420_UNORM:', '   case PIPE_FORMAT_G8_B8R8_420_UNORM:\n   case PIPE_FORMAT_X6G10_X6B10X6R10_420_UNORM:',1),
    ('   view->format = args->format;', '   const unsigned planes = util_format_get_num_planes(args->format);\n   view->format = args->format;',1),
    ('''      if (args->format == PIPE_FORMAT_R8_G8B8_420_UNORM ||
          args->format == PIPE_FORMAT_G8_B8R8_420_UNORM ||
          args->format == PIPE_FORMAT_G8_B8_R8_420_UNORM) {''','      if (planes > 1) {',2),
    ('         uint64_t base_addr[3];','         uint64_t base_addr[3] = {};',2),
    ('for (uint32_t i = 0; i < 3; i++) {','for (uint32_t i = 0; i < planes; i++) {',4)])
change('vulkan/tu_image.cc',[
    ('   case VK_FORMAT_G8_B8R8_2PLANE_420_UNORM:', '''   case VK_FORMAT_G10X6_B10X6R10X6_2PLANE_420_UNORM_3PACK16:
      /* Copy the 16-bit containers verbatim. Only the combined view samples P010. */
      return !plane ? PIPE_FORMAT_R16_UINT : PIPE_FORMAT_R16G16_UINT;

   case VK_FORMAT_G8_B8R8_2PLANE_420_UNORM:''',1),
    ('   if (format == VK_FORMAT_G8_B8_R8_3PLANE_420_UNORM ||','''   if (format == VK_FORMAT_G10X6_B10X6R10X6_2PLANE_420_UNORM_3PACK16 ||
       format == VK_FORMAT_G8_B8_R8_3PLANE_420_UNORM ||''',1)])
change('vulkan/tu_formats.cc',[
    ('''   if (!tiling_possible(vk_format) &&
       /* We don't actually support tiling for this format, but we need to
        * fake it as it's required by VK_KHR_sampler_ycbcr_conversion.
        */
       vk_format != VK_FORMAT_G8_B8_R8_3PLANE_420_UNORM) {''','''   /* Planar images can use a linear layout for VK_IMAGE_TILING_OPTIMAL. */
   if (!tiling_possible(vk_format) && vk_format_get_plane_count(vk_format) == 1) {''',1)])
p=w/'driver.patch'
p.write_text(''.join(patch),newline='\n')
print(hashlib.sha256(p.read_bytes()).hexdigest(),len(patch))
