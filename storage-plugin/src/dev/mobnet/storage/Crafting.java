package dev.mobnet.storage;

import io.papermc.paper.registry.RegistryAccess;
import io.papermc.paper.registry.RegistryKey;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.HashMap;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.bukkit.Bukkit;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.ItemType;
import org.bukkit.inventory.Recipe;
import org.bukkit.inventory.RecipeChoice;
import org.bukkit.inventory.ShapedRecipe;
import org.bukkit.inventory.ShapelessRecipe;

/** Crafting table recipes, the datapack's and other plugins' too, in the form the storage needs. */
final class Crafting {
    /** For each square that needs something, the items that will do. Squares with the least choice come first. */
    record Craft(ItemStack result, List<List<ItemStack>> squares) {
        /**
         * What to use for one craft, or null if there is not enough.
         *
         * @param spent what earlier crafts will already use of `have`
         */
        Map<ItemStack, Integer> plan(Map<ItemStack, Integer> have, Map<ItemStack, Integer> spent) {
            Map<ItemStack, Integer> use = new LinkedHashMap<>();
            for (List<ItemStack> square : squares) {
                ItemStack best = null;
                int most = 0;
                for (ItemStack option : square) {
                    Integer stored = have.get(option);
                    if (stored != null) {
                        int left = stored - spent.getOrDefault(option, 0) - use.getOrDefault(option, 0);
                        if (left > most) {
                            best = option;
                            most = left;
                        }
                    }
                }
                if (best == null) {
                    return null;
                }
                use.merge(best, 1, Integer::sum);
            }
            return use;
        }
    }

    private Crafting() {
    }

    /** All recipes, by what they make. */
    static Collection<List<Craft>> all() {
        Map<ItemStack, List<Craft>> all = new HashMap<>();
        for (Iterator<Recipe> i = Bukkit.recipeIterator(); i.hasNext(); ) {
            Recipe recipe = i.next();
            List<RecipeChoice> choices = new ArrayList<>();
            // others, such as dyeing a shulker box, make something that depends on what goes in
            if (recipe instanceof ShapedRecipe shaped) {
                for (String row : shaped.getShape()) {
                    row.chars().forEach(c -> choices.add(shaped.getChoiceMap().get((char) c)));
                }
            } else if (recipe instanceof ShapelessRecipe shapeless) {
                choices.addAll(shapeless.getChoiceList());
            } else {
                continue;
            }
            List<List<ItemStack>> squares = new ArrayList<>();
            choices.stream().filter(c -> c != null && !c.equals(RecipeChoice.empty())).forEach(c -> squares.add(options(c)));
            ItemStack result = recipe.getResult();
            if (result.isEmpty() || squares.isEmpty() || squares.stream().anyMatch(List::isEmpty)) {
                continue;
            }
            squares.sort(Comparator.comparingInt(List::size));
            all.computeIfAbsent(result.asOne(), k -> new ArrayList<>()).add(new Craft(result, List.copyOf(squares)));
        }
        return all.values();
    }

    /** Plain items only, unless the recipe asks for a special one: a stored item with a name or enchantments is never used up. */
    private static List<ItemStack> options(RecipeChoice choice) {
        return switch (choice) {
            case RecipeChoice.ExactChoice exact -> exact.getChoices().stream().map(ItemStack::asOne).toList();
            case RecipeChoice.MaterialChoice materials -> materials.getChoices().stream().filter(m -> !m.isAir()).map(ItemStack::of).toList();
            case RecipeChoice.ItemTypeChoice types -> types.itemTypes().resolve(RegistryAccess.registryAccess().getRegistry(RegistryKey.ITEM))
                    .stream().map(ItemType::createItemStack).toList();
            default -> List.of(); // the recipe is left out
        };
    }
}
