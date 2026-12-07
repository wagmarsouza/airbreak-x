SECTIONS { . = 0x0803F400; .text : { *(.text*) *(.rodata*) *(.data*) } . = 0x0803BD00; .kptail : { *(.kptail*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }
