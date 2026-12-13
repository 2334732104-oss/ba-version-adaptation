// Sanitized reference example — no offsets, no keys, no game assets.
// Purpose: show the shape of the client/server contract fix described in docs/09.

using System.Collections.Generic;
using System.Linq;

namespace LocalServer.Reference;

public sealed class MemoryLobbyRow
{
    public long UniqueId { get; init; }
}

public sealed class MemoryLobbyListResponse
{
    // Kept for older internal consumers.
    public List<MemoryLobbyRow>? MemoryLobbyDBs { get; set; }

    // Client contract field: the client consumes this id list.
    public List<long>? MemoryLobbyIds { get; set; }
}

public static class MemoryLobbyResponseMapper
{
    public static MemoryLobbyListResponse FromRows(IEnumerable<MemoryLobbyRow> rows)
    {
        var list = rows.ToList();
        return new MemoryLobbyListResponse
        {
            MemoryLobbyDBs = list,
            MemoryLobbyIds = list.Select(x => x.UniqueId).ToList()
        };
    }
}