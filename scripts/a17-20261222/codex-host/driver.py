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
    if rel.endswith('fd6_view.cc'):
        for chip,flag in [('A6XX','view->descriptor[3]'),('A8XX','descriptor[4]')]:
            a=new.index('         uint64_t base_addr[3];')
            end='         view->descriptor[4] = base_addr[0];' if chip=='A6XX' else '         descriptor[4] |= A8XX_TEX_MEMOBJ_4_BASE_U_LO'
            b=new.index(end,a)
            new=new[:a]+f'''         if (ubwc_enabled)
            {flag} |= {chip}_TEX_MEMOBJ_{flag[-2]}_FLAG;

'''+new[b:]
        new=new.replace('base_addr[1]','chroma_addr[0]').replace('base_addr[2]','chroma_addr[1]')
        new=new.replace('''         if (ubwc_enabled)
            view->descriptor[3] |= A6XX_TEX_MEMOBJ_3_FLAG;

''','')
        new=new.replace('''         view->descriptor[4] = base_addr[0];
         view->descriptor[5] |= base_addr[0] >> 32;
''','')
    patch.extend(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'a/'+rel,'b/'+rel))
    out=w/'mesa'/rel
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(new,encoding='utf8',newline='\n')
change('fdl/fd6_format_table.c',[
    ('   _T_(G8_B8_R8_420_UNORM,', '   _T_(X6G10_X6B10X6R10_420_UNORM, P010, WZYX),\n   _T_(G8_B8_R8_420_UNORM,',1)])
change('fdl/fd6_view.cc',[
    ('   case PIPE_FORMAT_G8_B8R8_420_UNORM:', '   case PIPE_FORMAT_G8_B8R8_420_UNORM:\n   case PIPE_FORMAT_X6G10_X6B10X6R10_420_UNORM:',1),
    ('   view->format = args->format;', '''   /* Multi-planar descriptors use one address per plane. With UBWC
    * each address points at the flags preceding the pixel data.
    */
   const unsigned planes = util_format_get_num_planes(args->format);
   uint64_t chroma_addr[2] = {};
   for (unsigned i = 1; i < planes; i++) {
      uint32_t offset = ubwc_enabled ?
         fdl_ubwc_offset(layouts[i], args->base_miplevel, args->base_array_layer) :
         fdl_surface_offset(layouts[i], args->base_miplevel, args->base_array_layer);
      chroma_addr[i - 1] = args->iova + offset;
   }

   view->format = args->format;''',1),
    ('      view->descriptor[4] = base_addr;', '''      if (planes > 1 && ubwc_enabled) {
         base_addr = ubwc_addr;
         view->descriptor[3] |= A6XX_TEX_MEMOBJ_3_FLAG;
      }
      view->descriptor[4] = base_addr;''',1),
    ('''      if (args->format == PIPE_FORMAT_R8_G8B8_420_UNORM ||
          args->format == PIPE_FORMAT_G8_B8R8_420_UNORM ||
          args->format == PIPE_FORMAT_G8_B8_R8_420_UNORM) {''','      if (planes > 1) {',2),
    ])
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
