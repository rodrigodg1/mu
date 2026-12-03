using MUnique.OpenMU.DataModel;
using MUnique.OpenMU.DataModel.Configuration.Items;
using MUnique.OpenMU.DataModel.Entities;
using MUnique.OpenMU.Web.ItemEditor;
using MUnique.OpenMU.Web.Shared.Components.ItemEdit;
using MUnique.OpenMU.Persistence;
using System.Reflection;

static void Check(bool value, string message) { if (!value) throw new Exception(message); }
Check(typeof(CatalogPlacement).Assembly.GetName().Version == System.Reflection.AssemblyName.GetAssemblyName("/references/MUnique.OpenMU.Web.Shared.dll").Version, "The overlay must retain the installed panel assembly version.");
var context = DispatchProxy.Create<IContext, TestContext>();
var armor = (ItemDefinition)EntityFixture.New(typeof(ItemDefinition));
armor.Group = 8; armor.Width = 2; armor.Height = 3; armor.MaximumItemLevel = 15; armor.Durability = 100;
var options = (ItemOptionDefinition)EntityFixture.New(typeof(ItemOptionDefinition));
options.PossibleOptions.Add(new IncreasableItemOption { OptionType = ItemOptionTypes.Excellent, Number = 1 });
options.PossibleOptions.Add(new IncreasableItemOption { OptionType = ItemOptionTypes.Excellent, Number = 2 });
armor.PossibleItemOptions.Add(options);
var luck = (ItemOptionDefinition)EntityFixture.New(typeof(ItemOptionDefinition));
luck.PossibleOptions.Add(new IncreasableItemOption { OptionType = ItemOptionTypes.Luck });
armor.PossibleItemOptions.Add(luck);
var made = CatalogItemFactory.Create(armor, new(new[] { armor }, 13, true, false, true), context);
Check(made.Level == 13, "The requested item level must reach the entity.");
Check(made.ItemOptions.Count == 3, "Luck and excellent options must create persistent option links.");
Check(new MUnique.OpenMU.Web.Shared.Components.ItemEdit.ItemViewModel(made, context).ExcellentOptions.Count == 2, "Options must survive reopening the item view model.");
var small = new ItemDefinition { Width = 1, Height = 1 };
var large = new ItemDefinition { Width = 2, Height = 3 };
var existing = new List<Item>();
var selection = new[] { large, large, large, large, large };
var plan = CatalogPlacement.Plan(selection, existing, StorageType.Inventory, 0);
Check(plan?.Count == 5, "A complete armor set must fit in an empty inventory.");
Check(existing.Count == 0, "Planning must not mutate stored items.");
var cells = new HashSet<int>();
foreach (var slot in plan!)
{
    Check(slot >= InventoryConstants.EquippableSlotsCount, "Equipment slots must not be overwritten.");
    var relative = slot - InventoryConstants.EquippableSlotsCount;
    Check(relative % 8 + 2 <= 8 && relative / 8 + 3 <= InventoryConstants.InventoryRows, "An item must stay within its section.");
    for (int y = 0; y < 3; y++) for (int x = 0; x < 2; x++) Check(cells.Add(slot + y * 8 + x), "Planned items must not overlap.");
}
for (int offset = 0; offset < InventoryConstants.InventoryRows * 8; offset++)
    existing.Add(new Item { Definition = small, ItemSlot = (byte)(InventoryConstants.EquippableSlotsCount + offset) });
int count = existing.Count;
Check(CatalogPlacement.Plan(selection, existing, StorageType.Inventory, 0) is null, "A full inventory must reject the entire selection.");
Check(existing.Count == count, "Failure must not add partial items.");
var extension = CatalogPlacement.Plan(new[] { small }, existing, StorageType.Inventory, 1);
Check(extension?[0] == InventoryConstants.FirstExtensionItemSlotIndex, "Only enabled extensions may receive items.");
var vault = Enumerable.Range(0, InventoryConstants.WarehouseSize).Select(i => new Item { Definition = small, ItemSlot = (byte)i }).ToList();
Check(CatalogPlacement.Plan(new[] { small }, vault, StorageType.Vault, 0) is null, "A full vault must be rejected.");
Check(CatalogPlacement.Plan(new[] { small }, vault, StorageType.Vault, 1)?[0] == InventoryConstants.WarehouseSize, "The extended vault must use its own section.");
Console.WriteLine("PASS: complete set placement, occupied cells, section boundaries, enabled extensions and no partial mutation.");
Console.WriteLine("PASS: level, luck and excellent option links survive reopening the editor model.");

public class TestContext : DispatchProxy
{
    protected override object Invoke(MethodInfo method, object[] args)
    {
        if (method.Name == "CreateNew" && method.IsGenericMethod) return EntityFixture.New(method.GetGenericArguments()[0]);
        if (method.Name == "DeleteAsync") return new ValueTask<bool>(true);
        throw new NotSupportedException(method.Name);
    }
}
public static class EntityFixture
{
    public static object New(Type type)
    {
        var entity = Activator.CreateInstance(type);
        foreach (var property in type.GetProperties())
            if (property.PropertyType.IsGenericType && property.PropertyType.GetGenericTypeDefinition() == typeof(ICollection<>))
                property.SetValue(entity, Activator.CreateInstance(typeof(List<>).MakeGenericType(property.PropertyType.GetGenericArguments())));
        return entity;
    }
}
