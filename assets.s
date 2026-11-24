.section .rodata
    .align 2
    .global _pictures
_pictures:
    .incbin "assets/title.pic"
    .incbin "assets/mesa.pic"
    .incbin "assets/vault.pic"
    .incbin "assets/fen.pic"
    .align 2
    .global _unitFrames
_unitFrames:
    .incbin "assets/union.spr"
    .incbin "assets/court.spr"
    .incbin "assets/choir.spr"
    .align 2
    .global _buildings
_buildings:
    .incbin "assets/buildings.spr"
    .align 2
    .global _roads
_roads:
    .incbin "assets/ground.spr"
    .align 2
    .global _sectorPlate
_sectorPlate:
    .incbin "assets/sector.rle"
    .align 2
    .global _meridianTurns
_meridianTurns:
    .incbin "assets/union-turns.bin"
    .align 2
    .global _biomeProps
_biomeProps:
    .incbin "assets/biome-props.bin"
