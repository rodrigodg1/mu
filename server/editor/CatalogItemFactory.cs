namespace MUnique.OpenMU.Web.Shared.Components.ItemEdit;

using MUnique.OpenMU.DataModel;
using MUnique.OpenMU.DataModel.Configuration.Items;
using MUnique.OpenMU.DataModel.Entities;
using MUnique.OpenMU.GameLogic;
using MUnique.OpenMU.Persistence;

/// <summary>Uses the editor's option lists so option links enter its persistence context.</summary>
public static class CatalogItemFactory
{
    public static Item Create(ItemDefinition definition, CatalogChoice choice, IContext context)
    {
        var item = context.CreateNew<Item>();
        var model = new ItemViewModel(item, context);
        model.Definition = definition;
        model.Level = (byte)Math.Min(choice.Level, definition.MaximumItemLevel);
        if (item.IsWearable()) model.Durability = item.GetMaximumDurabilityOfOnePiece();
        model.HasLuck = choice.Luck && model.PossibleLuckOption is not null;
        model.HasSkill = choice.Skill && item.CanHaveSkill();
        if (choice.Excellent)
            foreach (var option in model.PossibleExcellentOptions.SelectMany(o => o.PossibleOptions).Distinct())
                model.ExcellentOptions.Add(option);
        return item;
    }
}
