"""Make the pictures in a .docx or .pptx vector. python-docx and python-pptx only take bitmaps, so each PNG stays as
the fallback and the SVG is added beside it, the way Office 2019 and Microsoft 365 store an inserted SVG: they show the
vector, and Picture Format > Convert to Shape turns it into editable shapes. Older programs show the PNG."""
import pathlib
import posixpath
import zipfile

from lxml import etree

A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
REL = 'http://schemas.openxmlformats.org/package/2006/relationships'
CT = 'http://schemas.openxmlformats.org/package/2006/content-types'
SVGNS = 'http://schemas.microsoft.com/office/drawing/2016/SVG/main'
SVG_EXT = '{96DAC541-7B7A-43D3-8B79-37D633B846F1}'
NOT_IN_OFFICE = ('<mask', '<filter', '<pattern', '<foreignobject', '<image', '<style')   # Office draws these wrongly


def drawable(svg_path):
    """Whether Office can be trusted to draw this SVG; otherwise its PNG is the better picture."""
    text = pathlib.Path(svg_path).read_text(errors='replace').lower()
    return not any(mark in text for mark in NOT_IN_OFFICE)


def rels_of(part):
    folder, name = posixpath.split(part)
    return posixpath.join(folder, '_rels', name + '.rels')


def embed(document, pairs):
    """pairs: [(png, svg)]. Returns (pictures made vector, names of SVG files left as bitmaps)."""
    document = pathlib.Path(document)
    with zipfile.ZipFile(document) as z:
        entries = {n: z.read(n) for n in z.namelist()}
    wanted, skipped = {}, set()
    for png, svg in pairs:
        png, svg = pathlib.Path(png), pathlib.Path(svg)
        if png.exists() and svg.exists():
            wanted[png.read_bytes()] = svg
    vectors = {}                                     # media part of a png -> media part of its svg
    for name, data in list(entries.items()):
        if '/media/' in name and name.endswith('.png') and data in wanted:
            svg = wanted[data]
            if not drawable(svg):
                skipped.add(svg.name)
                continue
            vectors[name] = name[:-4] + '.svg'
            entries[vectors[name]] = svg.read_bytes()
    done = 0
    for part in [n for n in entries if n.endswith('.xml') and rels_of(n) in entries]:
        rels = etree.fromstring(entries[rels_of(part)])
        found = {}                                   # rId of a png -> rId of its new svg relationship
        for i, rel in enumerate(list(rels)):
            if rel.get('TargetMode') == 'External':
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(part), rel.get('Target')))
            if rel.get('Target').startswith('/'):
                target = rel.get('Target')[1:]
            if target in vectors:
                new = etree.SubElement(rels, f'{{{REL}}}Relationship')
                new.set('Id', f'rIdSvg{i + 1}')
                new.set('Type', rel.get('Type'))
                new.set('Target', rel.get('Target')[:-4] + '.svg')
                found[rel.get('Id')] = new.get('Id')
        if not found:
            continue
        root = etree.fromstring(entries[part])
        for blip in root.iter(f'{{{A}}}blip'):
            rid = found.get(blip.get(f'{{{R}}}embed'))
            if not rid:
                continue
            ext_list = blip.find(f'{{{A}}}extLst')
            if ext_list is None:
                ext_list = etree.SubElement(blip, f'{{{A}}}extLst')
            ext = etree.SubElement(ext_list, f'{{{A}}}ext', uri=SVG_EXT)
            etree.SubElement(ext, f'{{{SVGNS}}}svgBlip', nsmap={'asvg': SVGNS}).set(f'{{{R}}}embed', rid)
            done += 1
        for data_part, tree in ((part, root), (rels_of(part), rels)):
            entries[data_part] = etree.tostring(tree, xml_declaration=True, encoding='UTF-8', standalone=True)
    if done:
        types = etree.fromstring(entries['[Content_Types].xml'])
        if not any(e.get('Extension') == 'svg' for e in types.findall(f'{{{CT}}}Default')):
            etree.SubElement(types, f'{{{CT}}}Default', Extension='svg', ContentType='image/svg+xml')
            entries['[Content_Types].xml'] = etree.tostring(types, xml_declaration=True, encoding='UTF-8', standalone=True)
        with zipfile.ZipFile(document, 'w', zipfile.ZIP_DEFLATED) as z:
            for name, data in entries.items():
                z.writestr(name, data)
    return done, sorted(skipped)
