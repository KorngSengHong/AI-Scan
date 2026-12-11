import json
import os
from datetime import datetime
import tensorflow as tf

IMAGE_SIZE = (128, 128)
BATCH_SIZE = 32
EPOCHS = 10
CLASS_NAMES = ["cat", "coffee"]

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TRAIN_DIR = os.path.join(PROJECT_DIR, "dataset", "train")
TEST_DIR = os.path.join(PROJECT_DIR, "dataset", "test")
MODELS_DIR = os.path.join(PROJECT_DIR, "models")
MODEL_PATH = os.path.join(MODELS_DIR, "cat_coffee_model.keras")
ONNX_MODEL_PATH = os.path.join(MODELS_DIR, "cat_coffee_model.onnx")
LABELS_PATH = os.path.join(MODELS_DIR, "labels.json")
TRAINING_HISTORY_PATH = os.path.join(MODELS_DIR, "training_history.json")

SUPPORTED_EXTENSIONS = {".bmp", ".gif", ".jpeg", ".jpg", ".png", ".webp"}


def count_images(folder):
    if not os.path.isdir(folder):
        return 0
    return sum(
        1
        for name in os.listdir(folder)
        if os.path.isfile(os.path.join(folder, name))
        and os.path.splitext(name)[1].lower() in SUPPORTED_EXTENSIONS
    )


def validate_dataset():
    problems = []
    for split_name, split_dir in (("training", TRAIN_DIR), ("test", TEST_DIR)):
        if not os.path.isdir(split_dir):
            problems.append(f"Missing {split_name} dataset folder: {split_dir}")
            continue

        for class_name in CLASS_NAMES:
            class_dir = os.path.join(split_dir, class_name)
            image_count = count_images(class_dir)
            if image_count == 0:
                problems.append(
                    f"Missing {split_name} images for '{class_name}': "
                    f"{class_dir}"
                )
            else:
                print(f"Found {image_count} {split_name} image(s) for '{class_name}'.")

    if problems:
        raise FileNotFoundError(
            "The dataset is incomplete.\n- " + "\n- ".join(problems)
        )


def export_onnx_model(model):
    import tf2onnx

    input_signature = [
        tf.TensorSpec([None, IMAGE_SIZE[0], IMAGE_SIZE[1], 3], tf.float32, name="images")
    ]

    @tf.function(input_signature=input_signature)
    def serving_function(images):
        return {"probabilities": model(images, training=False)}

    tf2onnx.convert.from_function(
        serving_function,
        input_signature=input_signature,
        opset=15,
        output_path=ONNX_MODEL_PATH
    )


def main():
    validate_dataset()

    train_data = tf.keras.utils.image_dataset_from_directory(
        TRAIN_DIR,
        class_names=CLASS_NAMES,
        image_size=IMAGE_SIZE,
        batch_size=BATCH_SIZE,
        label_mode="categorical",
        seed=123
    )
    test_data = tf.keras.utils.image_dataset_from_directory(
        TEST_DIR,
        class_names=CLASS_NAMES,
        image_size=IMAGE_SIZE,
        batch_size=BATCH_SIZE,
        label_mode="categorical",
        shuffle=False,
        seed=123
    )

    os.makedirs(MODELS_DIR, exist_ok=True)
    with open(LABELS_PATH, "w", encoding="utf-8") as f:
        json.dump(CLASS_NAMES, f)

    autotune = tf.data.AUTOTUNE
    train_data = train_data.prefetch(autotune)
    test_data = test_data.prefetch(autotune)

    model = tf.keras.Sequential([
        tf.keras.layers.Input(shape=(128, 128, 3)),
        tf.keras.layers.Rescaling(1.0 / 255),
        tf.keras.layers.RandomFlip("horizontal"),
        tf.keras.layers.RandomRotation(0.08),
        tf.keras.layers.Conv2D(32, 3, activation="relu"),
        tf.keras.layers.MaxPooling2D(),
        tf.keras.layers.Conv2D(64, 3, activation="relu"),
        tf.keras.layers.MaxPooling2D(),
        tf.keras.layers.Conv2D(128, 3, activation="relu"),
        tf.keras.layers.MaxPooling2D(),
        tf.keras.layers.Flatten(),
        tf.keras.layers.Dense(128, activation="relu"),
        tf.keras.layers.Dropout(0.3),
        tf.keras.layers.Dense(2, activation="softmax")
    ])

    model.compile(
        optimizer="adam",
        loss="categorical_crossentropy",
        metrics=["accuracy"]
    )

    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=3,
            restore_best_weights=True
        )
    ]

    training_history = model.fit(
        train_data,
        validation_data=test_data,
        epochs=EPOCHS,
        callbacks=callbacks
    )

    test_metrics = model.evaluate(test_data, return_dict=True)
    model.save(MODEL_PATH)
    export_onnx_model(model)
    epoch_metrics = []
    for index, loss in enumerate(training_history.history["loss"]):
        epoch_metrics.append({
            "epoch": index + 1,
            "loss": float(loss),
            "accuracy": float(training_history.history["accuracy"][index]),
            "validation_loss": float(training_history.history["val_loss"][index]),
            "validation_accuracy": float(
                training_history.history["val_accuracy"][index]
            )
        })

    training_report = {
        "trained_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "train_images": {
            class_name: count_images(os.path.join(TRAIN_DIR, class_name))
            for class_name in CLASS_NAMES
        },
        "test_images": {
            class_name: count_images(os.path.join(TEST_DIR, class_name))
            for class_name in CLASS_NAMES
        },
        "epochs_completed": len(epoch_metrics),
        "epochs": epoch_metrics,
        "test_loss": float(test_metrics["loss"]),
        "test_accuracy": float(test_metrics["accuracy"])
    }
    with open(TRAINING_HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(training_report, f, indent=2)

    print(f"Test accuracy: {training_report['test_accuracy'] * 100:.2f}%")
    print(f"Saved {MODEL_PATH}")
    print(f"Saved {ONNX_MODEL_PATH}")
    print(f"Saved {TRAINING_HISTORY_PATH}")

if __name__ == "__main__":
    main()
