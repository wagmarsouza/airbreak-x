SECTIONS { . = 0x0803FC00; .text : { *(.text*) *(.rodata*) *(.data*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }
