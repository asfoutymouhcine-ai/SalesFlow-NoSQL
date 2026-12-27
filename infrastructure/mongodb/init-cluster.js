// Identification du serveur
const node = process.env.SALES_NODE;

// Configuration des Replica Sets
const configs = {
    configsvr: {
        _id: "configRS",
        configsvr: true,
        members: [
            { _id: 0, host: "configsvr:27019" }
        ]
    },

    shard1a: {
        _id: "shard1RS",
        members: [
            { _id: 0, host: "shard1a:27018" },
            { _id: 1, host: "shard1b:27018" },
            { _id: 2, host: "shard1c:27018" }
        ]
    },

    shard2a: {
        _id: "shard2RS",
        members: [
            { _id: 0, host: "shard2a:27018" },
            { _id: 1, host: "shard2b:27018" },
            { _id: 2, host: "shard2c:27018" }
        ]
    }
};

// Initialisation des Replica Sets
if (configs[node]) {

    try {
        rs.status();
        print("Replica Set deja initialise");

    } catch (error) {

        if (error.code === 94) {
            print("Initialisation de " + node);
            const result = rs.initiate(configs[node]);

            if (result.ok !== 1) {
                throw new Error(result.errmsg);
            }
        } else {
            throw error;
        }
    }

    // Attendre l'election du Primary
    let ready = false;

    for (let i = 0; i < 90; i++) {

        const status = rs.status();

        if (status.set !== configs[node]._id) {
            throw new Error("Replica Set incorrect");
        }

        const primary = status.members.find(
            m => m.stateStr === "PRIMARY"
        );

        if (primary) {
            print("Primary actif : " + primary.name);
            ready = true;
            break;
        }

        sleep(2000);
    }

    if (!ready) {
        throw new Error("Aucun Primary disponible");
    }
}

// Configuration de Mongos
else if (node === "mongos") {

    const admin = db.getSiblingDB("admin");

    const result = admin.runCommand({
        listShards: 1
    });

    if (result.ok !== 1) {
        throw new Error(result.errmsg);
    }

    const shards = result.shards;

    // Ajouter Shard 1 si absent
    if (!shards.some(s => s._id === "shard1RS")) {

        sh.addShard(
            "shard1RS/shard1a:27018,shard1b:27018,shard1c:27018"
        );

        print("Shard 1 ajoute");
    }

    // Ajouter Shard 2 si absent
    if (!shards.some(s => s._id === "shard2RS")) {

        sh.addShard(
            "shard2RS/shard2a:27018,shard2b:27018,shard2c:27018"
        );

        print("Shard 2 ajoute");
    }

    // Configuration de la base SalesFlow
    const configDB = db.getSiblingDB("config");
    const salesDB = db.getSiblingDB("salesflow");

    if (!configDB.databases.findOne({ _id: "salesflow" })) {
        sh.enableSharding("salesflow");
    }

    // Verification du Sharding
    const collection = configDB.collections.findOne({
        _id: "salesflow.ventes"
    });

    if (!collection) {

        if (salesDB.ventes.findOne()) {
            throw new Error(
                "Collection non vide : verification manuelle necessaire"
            );
        }

        sh.shardCollection(
            "salesflow.ventes",
            { _id: "hashed" }
        );

        print("Sharding configure");

    } else if (collection.key._id === "hashed") {

        print("Sharding deja configure");

    } else {
        throw new Error("Cle de Sharding incorrecte");
    }

    print("Configuration MongoDB terminee");

} else {
    throw new Error("Serveur inconnu");
}