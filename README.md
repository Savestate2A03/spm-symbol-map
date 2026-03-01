# spm-symbol-map
This tool creates a dolphin symbol map based on the current files in [decomp](https://github.com/SeekyCt/spm-decomp/).

Running it will grab the necessary files from the repo to resolve symbols (static and relative) for the different supported versions of the game. As of now, those versions are "JP0", "KR0", and "EU0". Feel free to make an MR with other versions as additional versions get added.

## Outputs
Outputs symbol maps for each supported version:
- `R8PK01.map` - Korea (Rev. 0)
- `R8PJ01.map` - Japan (Rev. 0)
- `R8PP01.map` - Europe (Rev. 0)

## Using in Dolphin

### Initial Load
To load them into Dolphin, launch a supported game and go to **Symbols** > **Load Other Map File...**

<img width="643" height="394" alt="image" src="https://github.com/user-attachments/assets/1e1f1312-f13c-4b32-b3fa-83697024e0a8" />

### Setting Default
Afterwards, go to **Symbols** > **Save Symbol Map** to have it auto-load when you pick **Symbols** > **Load Symbol Map**

<img width="1221" height="768" alt="image" src="https://github.com/user-attachments/assets/00b43e07-78f0-403d-bc73-4807530d4f5d" />

## Symbol Map Info

The generated symbol maps have function and data sections defined in them. You can use the Dolphin debugger to jump to locations for both.

### Functions

<img width="1206" height="776" alt="image" src="https://github.com/user-attachments/assets/bf9ee572-2be6-40e1-9621-f6181d8fee90" />

### Data

<img width="1206" height="597" alt="image" src="https://github.com/user-attachments/assets/87052d37-0439-4fd2-bd5a-9c0db92d46fc" />
