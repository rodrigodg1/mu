namespace MUnique.OpenMU.Web.Shared.Components.ItemEdit;

using MUnique.OpenMU.DataModel.Configuration.Items;

/// <summary>A reviewed catalog selection, not yet persisted.</summary>
public sealed record CatalogChoice(IReadOnlyList<ItemDefinition> Items, byte Level, bool Luck, bool Skill, bool Excellent);
