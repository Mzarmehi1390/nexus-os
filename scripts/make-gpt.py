#!/usr/bin/env python3
"""Build a deterministic GPT disk image from an ESP image and an ext4 image.

Usage: make-gpt.py <esp.img> <rootfs.ext4> <out.img>
Fixed GUIDs make the partition layout reproducible and give the kernel a
stable root=PARTUUID.
"""
import struct
import sys
import zlib

DISK_GUID = "6e657875-732d-4d31-8000-000000000000"
ESP_PART_GUID = "6e657875-732d-4d31-8000-000000000001"
ROOT_PART_GUID = "6e657875-732d-4d31-8000-000000000002"
ESP_TYPE_GUID = "C12A7328-F81F-11D2-BA4B-00A0C93EC93B"
LINUX_FS_TYPE_GUID = "0FC63DAF-8483-4772-8E79-3D69D8477DE4"
SECTOR = 512
ALIGN_SECTORS = 2048  # 1 MiB


def guid_bytes(text: str) -> bytes:
    parts = text.split("-")
    assert len(parts) == 5 and [len(p) for p in parts] == [8, 4, 4, 4, 12], text
    raw = bytes.fromhex("".join(parts))
    return raw[3::-1] + raw[5:3:-1] + raw[7:5:-1] + raw[8:]


def entry(name, type_guid, part_guid, first_lba, last_lba, attrs=0):
    e = bytearray(128)
    e[0:16] = guid_bytes(type_guid)
    e[16:32] = guid_bytes(part_guid)
    e[32:40] = struct.pack("<Q", first_lba)
    e[40:48] = struct.pack("<Q", last_lba)
    e[48:56] = struct.pack("<Q", attrs)
    encoded = name.encode("utf-16-le")
    e[56:56 + len(encoded)] = encoded
    return bytes(e)


def header(signature, revision, header_size, crc32, current_lba, backup_lba,
           first_usable, last_usable, disk_guid, entries_lba, num_entries,
           entry_size, entries_crc):
    h = bytearray(92)
    struct.pack_into("<8sIIIIQQQQ16sQIII", h, 0,
                     signature, revision, header_size, crc32, 0,
                     current_lba, backup_lba, first_usable, last_usable,
                     guid_bytes(disk_guid), entries_lba, num_entries,
                     entry_size, entries_crc)
    return bytes(h)


def build_gpt(total_sectors, parts):
    entries = bytearray(128 * 128)
    for i, p in enumerate(parts):
        entries[i * 128:(i + 1) * 128] = p
    entries_crc = zlib.crc32(entries) & 0xFFFFFFFF
    first_usable = 34
    last_usable = total_sectors - 34

    primary = header(b"EFI PART", 0x00010000, 92, 0, 1, total_sectors - 1,
                     first_usable, last_usable, DISK_GUID, 2, 128, 128,
                     entries_crc)
    hdr_crc = zlib.crc32(primary) & 0xFFFFFFFF
    primary = primary[:16] + struct.pack("<I", hdr_crc) + primary[20:]

    backup_entries_lba = total_sectors - 33
    backup = header(b"EFI PART", 0x00010000, 92, 0, total_sectors - 1, 1,
                    first_usable, last_usable, DISK_GUID, backup_entries_lba,
                    128, 128, entries_crc)
    backup_crc = zlib.crc32(backup) & 0xFFFFFFFF
    backup = backup[:16] + struct.pack("<I", backup_crc) + backup[20:]

    # Protective MBR.
    mbr = bytearray(512)
    mbr[446:462] = struct.pack("<B3sB3sII", 0x00, b"\x00\x02\x00", 0xEE,
                               b"\xff\xff\xff", 1,
                               min(total_sectors - 1, 0xFFFFFFFF))
    mbr[510:512] = b"\x55\xaa"
    return bytes(mbr), primary, entries, backup, entries, backup


def main():
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    esp_path, root_path, out_path = sys.argv[1:4]
    esp = open(esp_path, "rb").read()
    root = open(root_path, "rb").read()
    esp_sectors = (len(esp) + SECTOR - 1) // SECTOR
    root_sectors = (len(root) + SECTOR - 1) // SECTOR
    esp_start = ALIGN_SECTORS
    esp_end = esp_start + esp_sectors - 1
    root_start = esp_end + 1
    root_end = root_start + root_sectors - 1
    total_sectors = root_end + 1 + 34

    parts = [
        entry("Nexus ESP", ESP_TYPE_GUID, ESP_PART_GUID, esp_start, esp_end),
        entry("Nexus Root", LINUX_FS_TYPE_GUID, ROOT_PART_GUID, root_start, root_end),
    ]
    mbr, primary, primary_entries, backup, backup_entries, backup_header = build_gpt(total_sectors, parts)

    with open(out_path, "wb") as f:
        f.truncate(total_sectors * SECTOR)
        f.seek(0)
        f.write(mbr)
        f.seek(1 * SECTOR)
        f.write(primary)
        f.seek(2 * SECTOR)
        f.write(primary_entries)
        f.seek(esp_start * SECTOR)
        f.write(esp)
        f.seek(root_start * SECTOR)
        f.write(root)
        f.seek((total_sectors - 33) * SECTOR)
        f.write(backup_entries)
        f.seek((total_sectors - 1) * SECTOR)
        f.write(backup_header)

    print(f"image: {out_path}")
    print(f"total_bytes: {total_sectors * SECTOR}")
    print(f"esp_offset_bytes: {esp_start * SECTOR}")
    print(f"esp_size_bytes: {len(esp)}")
    print(f"root_offset_bytes: {root_start * SECTOR}")
    print(f"root_size_bytes: {len(root)}")
    print(f"root_partuuid: {ROOT_PART_GUID}")


if __name__ == "__main__":
    main()
