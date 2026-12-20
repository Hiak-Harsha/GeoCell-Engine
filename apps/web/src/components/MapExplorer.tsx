import { useEffect, useRef } from "react";
import maplibregl from "maplibre-gl";

interface MapExplorerProps {
  latitude: number | null;
  longitude: number | null;
  label?: string;
}

export function MapExplorer({ latitude, longitude, label }: MapExplorerProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const markerRef = useRef<maplibregl.Marker | null>(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = new maplibregl.Map({
      container: containerRef.current,
      style: {
        version: 8,
        sources: {
          osm: {
            type: "raster",
            tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
            tileSize: 256,
            attribution: "© OpenStreetMap contributors",
          },
        },
        layers: [{ id: "osm", type: "raster", source: "osm" }],
      },
      center: [longitude ?? 83.3012, latitude ?? 17.7231],
      zoom: latitude && longitude ? 14 : 11,
    });
    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || latitude === null || longitude === null) return;
    map.flyTo({ center: [longitude, latitude], zoom: 14 });
    if (markerRef.current) markerRef.current.remove();
    markerRef.current = new maplibregl.Marker({ color: "#38bdf8" })
      .setLngLat([longitude, latitude])
      .setPopup(new maplibregl.Popup().setText(label ?? "Estimated Position"))
      .addTo(map);
  }, [latitude, longitude, label]);

  return (
    <div
      ref={containerRef}
      style={{ width: "100%", height: "440px", borderRadius: "8px", border: "1px solid #1e293b" }}
    />
  );
}
