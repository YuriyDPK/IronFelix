#if WITH_EDITOR
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "StaticMeshResources.h"
#include "StaticMeshCompiler.h"
#include "StaticMeshAttributes.h"
#include "MeshDescription.h"
#include "HAL/IConsoleManager.h"
#include "UObject/MetaData.h"
#include "UObject/Package.h"
#include "Misc/PackageName.h"

namespace CityMeshAudit
{
	static int32 Invalid(UStaticMesh* Mesh, int64& Vertices)
	{
		auto* Data=Mesh->GetRenderData();
		if (!Data || !Data->LODResources.Num())
		{
			UE_LOG(LogTemp,Error,TEXT("CITY_MISSING_BUFFER %s"),*Mesh->GetName());
			return -1;
		}
		int32 Errors=0;
		for (const auto& Lod:Data->LODResources)
		{
			const auto& B=Lod.VertexBuffers.StaticMeshVertexBuffer;
			Vertices+=B.GetNumVertices();
			for (uint32 I=0;I<B.GetNumVertices();++I)
			{
				const FVector3f X=B.VertexTangentX(I), Y=B.VertexTangentY(I), Z=B.VertexTangentZ(I);
				if (X.IsNearlyZero() || Y.IsNearlyZero() || Z.IsNearlyZero() || (X-Z).IsNearlyZero(1.f/255.f)) ++Errors;
			}
		}
		return Errors;
	}

	// Inspect actual LOD buffers, including the Nanite fallback. Run after loading all WP descriptors.
	static void Audit(UWorld* World)
	{
		if (!World || !World->GetMapName().EndsWith(TEXT("Petrograd_Blockout"))) return;
		FStaticMeshCompilingManager::Get().FinishAllCompilation();
		TSet<UStaticMesh*> Seen;
		int64 Vertices=0, Bad=0;
		int32 Affected=0;
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			TInlineComponentArray<UStaticMeshComponent*> Parts(*It);
			for (auto* Part : Parts)
			{
				UStaticMesh* Mesh=Part->GetStaticMesh();
				if (!Mesh || !Mesh->GetName().StartsWith(TEXT("SM_Nev_")) || Seen.Contains(Mesh)) continue;
				Seen.Add(Mesh);
				const int32 Errors=Invalid(Mesh,Vertices);
				if (Errors)
				{
					UE_LOG(LogTemp,Display,TEXT("CITY_BAD_BASIS %s %d"),*Mesh->GetPathName(),Errors);
					++Affected;
					Bad+=Errors;
				}
			}
		}
		UE_LOG(LogTemp,Display,TEXT("CITY_BASIS meshes=%d vertices=%lld affected=%d bad=%lld"),Seen.Num(),Vertices,Affected,Bad);
	}
	// Imported FBX corners may have parallel tangents or no tangent on legacy meshes.
	// Keep every valid authored corner and derive only missing frames from the face UVs.
	static int32 Repair(FMeshDescription& Source)
	{
		FStaticMeshAttributes A(Source);
		auto N=A.GetVertexInstanceNormals();
		auto T=A.GetVertexInstanceTangents();
		auto S=A.GetVertexInstanceBinormalSigns();
		auto UV=A.GetVertexInstanceUVs();
		auto Positions=Source.GetVertexPositions();
		int32 Changed=0;
		if (!UV.GetNumChannels())return 0;
		for (FTriangleID Id:Source.Triangles().GetElementIDs())
		{
			const auto Corners=Source.GetTriangleVertexInstances(Id);
			auto P=[&](int32 Index){return FVector(Positions[Source.GetVertexInstanceVertex(Corners[Index])]);};
			for (FVertexInstanceID V:Corners)
			{
				FVector Normal(N[V]), Tangent(T[V]);
				if (!Normal.Normalize())continue;
				if (Tangent.Normalize() && FMath::Abs(Normal.Dot(Tangent))<.999 && !FMath::IsNearlyZero(S[V])) continue;
				const FVector2D U=FVector2D(UV[Corners[1]])-FVector2D(UV[Corners[0]]);
				const FVector2D W=FVector2D(UV[Corners[2]])-FVector2D(UV[Corners[0]]);
				const FVector D=P(1)-P(0), E=P(2)-P(0);
				Tangent=(D*W.Y-E*U.Y)*FMath::Sign(U.X*W.Y-U.Y*W.X);
				Tangent-=Normal*Tangent.Dot(Normal);
				if(!Tangent.Normalize())
				{
					FVector Other;
					Normal.FindBestAxisVectors(Tangent,Other);
				}
				T[V]=FVector3f(Tangent);
				S[V]=Normal.Dot(D.Cross(E))*(U.X*W.Y-U.Y*W.X)<0 ? -1.f : 1.f;
				++Changed;
			}
		}
		return Changed;
	}

	// Only the unsaved, content-addressed asset from the FBX task may enter this path.
	// Commit corrected corners before the final Nanite / distance-field build.
	static void PrepareImport(const TArray<FString>& Args)
	{
		if (Args.Num()!=1 || !Args[0].StartsWith(TEXT("/Game/Environment/Nevsky/Meshes/"))) return;
		auto* Mesh=FindObject<UStaticMesh>(nullptr,*Args[0]);
		if (!Mesh || !Mesh->GetName().StartsWith(TEXT("SM_Nev_F")) ||
			FPackageName::DoesPackageExist(Mesh->GetOutermost()->GetName())) return;
		FStaticMeshCompilingManager::Get().FinishCompilation({Mesh});
		auto* Description=Mesh->GetMeshDescription(0);
		if (!Description) return;
		const int32 Repaired=Repair(*Description);
		if (Repaired) Mesh->CommitMeshDescription(0);
		Mesh->GetOutermost()->GetMetaData().SetValue(Mesh,TEXT("IronBasisPrepared"),TEXT("1"));
		UE_LOG(LogTemp,Display,TEXT("CITY_IMPORT_FRAMES %s repaired=%d"),*Mesh->GetName(),Repaired);
	}
	static FAutoConsoleCommand PrepareCommand(TEXT("IronFelix.PrepareCityBasis"),TEXT("Prepare a new generated mesh before initial save"),
		FConsoleCommandWithArgsDelegate::CreateStatic(&PrepareImport));

	// Explicit editor-only migration. A caller must separately approve and save each clean package.
	static void Fix(const TArray<FString>& Args)
	{
		if (!FParse::Param(FCommandLine::Get(),TEXT("CityRepairBasis")) || Args.Num()>12)return;
		TArray<UStaticMesh*> Batch;
		TMap<UStaticMesh*,uint32> SourceCrc;
		auto PositionsCrc=[](const FMeshDescription& D)
		{
			const auto Positions=D.GetVertexPositions().GetRawArray();
			return FCrc::MemCrc32(Positions.GetData(),Positions.Num()*sizeof(FVector3f),D.Triangles().Num());
		};
		TArray<FString> Clean;
		for(const FString& Path:Args)
		{
			if(!Path.StartsWith(TEXT("/Game/Environment/Nevsky/Meshes/")))continue;
			auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
			if (!Mesh || Mesh->GetOutermost()->IsDirty())continue;
			FStaticMeshCompilingManager::Get().FinishCompilation({Mesh});
			int64 V=0;
			const int32 Before=Invalid(Mesh,V);
			if (Before<1)continue;
			auto* Source=Mesh->GetMeshDescription(0);
			if(!Source) continue;
			SourceCrc.Add(Mesh,PositionsCrc(*Source));
			const int32 Count=Repair(*Source);
			UE_LOG(LogTemp,Display,TEXT("CITY_SOURCE %s render=%d repaired=%d"),*Mesh->GetName(),Before,Count);
			// Auto replaces the authored relative error with a platform default on large meshes.
			auto& Nanite=Mesh->GetNaniteSettings();
			if(Nanite.bEnabled && Nanite.FallbackPercentTriangles==1.f && Nanite.FallbackRelativeError==0.f)
				Nanite.FallbackTarget=ENaniteFallbackTarget::PercentTriangles;
			else if(!Count)continue;
			Mesh->GetSourceModel(0).BuildSettings.bRecomputeTangents=false;
			Mesh->CommitMeshDescription(0);
			Batch.Add(Mesh);
		}
		if(Batch.IsEmpty())return;
		UStaticMesh::BatchBuild(Batch,false);
		FStaticMeshCompilingManager::Get().FinishCompilation(Batch);
		for(auto* Mesh:Batch)
		{
			int64 V=0;
			const int32 After=Invalid(Mesh,V);
			UE_LOG(LogTemp,Display,TEXT("CITY_REPAIR %s remaining=%d"),*Mesh->GetName(),After);
			const auto* Source=Mesh->GetMeshDescription(0);
			if(!After && Source && SourceCrc.FindChecked(Mesh)==PositionsCrc(*Source))
				Clean.Add(Mesh->GetPathName());
		}
		FFileHelper::SaveStringArrayToFile(Clean,*(FPaths::ProjectSavedDir()/TEXT("Validation/Clean.txt")));
	}
	static FAutoConsoleCommand RepairCommand(TEXT("IronFelix.RepairCityMeshes"), TEXT("Repair a batch of generated FBX frames in memory."),
		FConsoleCommandWithArgsDelegate::CreateStatic(&Fix));
	static FAutoConsoleCommandWithWorld Command(TEXT("IronFelix.AuditCityMeshes"), TEXT("Check rendered tangent frames in the loaded city."),
		FConsoleCommandWithWorldDelegate::CreateStatic(&Audit));
}
#endif
