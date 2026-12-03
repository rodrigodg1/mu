namespace MUnique.OpenMU.Web.Shared.Components.ItemEdit;

using MUnique.OpenMU.DataModel;
using MUnique.OpenMU.DataModel.Configuration.Items;
using MUnique.OpenMU.DataModel.Entities;
using MUnique.OpenMU.Web.ItemEditor;

/// <summary>Plans an entire selection before creating any persistent item.</summary>
public static class CatalogPlacement
{
    public static IReadOnlyList<byte>? Plan(IReadOnlyList<ItemDefinition> definitions, IEnumerable<Item> existing, StorageType type, byte extensions)
    {
        var pending = existing.ToList();
        var slots = new List<byte>();
        var sections = new List<(int Start, int Rows)>();
        if (type == StorageType.Inventory)
        {
            sections.Add((InventoryConstants.EquippableSlotsCount, InventoryConstants.InventoryRows));
            for (int i = 0; i < Math.Min(extensions, InventoryConstants.MaximumNumberOfExtensions); i++)
                sections.Add((InventoryConstants.FirstExtensionItemSlotIndex + i * InventoryConstants.RowsOfOneExtension * InventoryConstants.RowSize, InventoryConstants.RowsOfOneExtension));
        }
        else
        {
            sections.Add((0, InventoryConstants.WarehouseRows));
            if (extensions > 0) sections.Add((InventoryConstants.WarehouseSize, InventoryConstants.WarehouseRows));
        }
        foreach (var definition in definitions)
        {
            var item = new Item { Definition = definition };
            byte? found = null;
            foreach (var section in sections)
            {
                for (int offset = 0; offset < section.Rows * InventoryConstants.RowSize; offset++)
                {
                    int slot = section.Start + offset;
                    int column = offset % InventoryConstants.RowSize;
                    int row = offset / InventoryConstants.RowSize;
                    var occupied = pending.Where(i => i.ItemSlot >= section.Start && i.ItemSlot < section.Start + section.Rows * InventoryConstants.RowSize)
                        .SelectMany(i => Enumerable.Range(0, i.Definition?.Height ?? 1).SelectMany(y => Enumerable.Range(0, i.Definition?.Width ?? 1).Select(x => i.ItemSlot + y * InventoryConstants.RowSize + x))).ToHashSet();
                    bool fits = definition.Width > 0 && definition.Height > 0 && column + definition.Width <= InventoryConstants.RowSize && row + definition.Height <= section.Rows
                        && Enumerable.Range(0, definition.Height).All(y => Enumerable.Range(0, definition.Width).All(x => !occupied.Contains(slot + y * InventoryConstants.RowSize + x)));
                    if (slot <= byte.MaxValue && fits)
                    { found = (byte)slot; break; }
                }
                if (found is not null) break;
            }
            if (found is null) return null;
            item.ItemSlot = found.Value;
            pending.Add(item);
            slots.Add(found.Value);
        }
        return slots;
    }
}
